#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Selecting戦略 + 推移律検証による評価スクリプト

推移律検証を用いて偽陽性を削減する評価を実行します。
1回のLLM呼び出しで、一次判定→推移律検証→最終判断を実行します。
"""

import asyncio
import aiohttp
import time
import json
import pickle
import yaml
import os
import argparse
import random
import re
import itertools
from sklearn.metrics import (
    adjusted_rand_score,
    normalized_mutual_info_score,
    homogeneity_completeness_v_measure
)
from tqdm.asyncio import tqdm
import networkx as nx

# --- グローバル変数 ---
BIB_DATA = {}
GROUND_TRUTH_CLUSTERS = {}
CACHE_DATA = {}
CACHE_FILE = "llm_evaluation_cache_transitivity.pkl"

# デフォルト設定
DEFAULT_OLLAMA_URL = "http://localhost:11434"
DEFAULT_MODEL = "llama3.1:8b"
MAX_CONCURRENT_REQUESTS = 5
MAX_RETRIES = 3  # パース失敗時の最大リトライ回数


def load_cache():
    """キャッシュファイルを読み込む"""
    global CACHE_DATA
    CACHE_DATA = {}
    
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, 'rb') as f:
                CACHE_DATA = pickle.load(f)
            print(f"キャッシュを読み込みました: {len(CACHE_DATA)} 件")
        except Exception as e:
            print(f"キャッシュファイルの読み込みに失敗: {e}")
    else:
        print("新しいキャッシュファイルを作成します。")


def save_cache(pbar=None):
    """キャッシュをファイルに保存する"""
    global CACHE_DATA
    try:
        with open(CACHE_FILE, 'wb') as f:
            pickle.dump(CACHE_DATA, f)
        
        message = f"キャッシュを保存しました: {len(CACHE_DATA)} 件"
        if pbar:
            pbar.write(message)
        else:
            print(message)
    except Exception as e:
        error_message = f"キャッシュファイルの保存に失敗: {e}"
        if pbar:
            pbar.write(error_message)
        else:
            print(error_message)


def load_bib_data_and_gt_clusters(yaml_path):
    """YAMLファイルから書誌データと正解クラスタ情報を読み込む"""
    global BIB_DATA, GROUND_TRUTH_CLUSTERS
    
    if not os.path.exists(yaml_path):
        raise FileNotFoundError(f"YAMLファイルが見つかりません: {yaml_path}")
    
    with open(yaml_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)
    
    BIB_DATA = {}
    GROUND_TRUTH_CLUSTERS = {}
    
    if 'records' in data:
        orphan_counter = 0
        
        for cluster_id, records in data['records'].items():
            cluster_id_str = str(cluster_id)
            for record in records:
                record_id = record['id']
                bib_record = record['data'].copy()
                bib_record['record_id'] = record_id
                BIB_DATA[record_id] = bib_record
                
                if len(records) == 1:
                    GROUND_TRUTH_CLUSTERS[record_id] = f"gt_orphan_{orphan_counter}"
                    orphan_counter += 1
                else:
                    GROUND_TRUTH_CLUSTERS[record_id] = cluster_id_str
    else:
        raise ValueError("YAMLファイルに 'records' キーがありません")
    
    print(f"データを読み込みました: {len(BIB_DATA)} レコード")
    print(f"正解クラスタ情報を読み込みました: {len(GROUND_TRUTH_CLUSTERS)} レコード")


def load_evaluation_candidates(json_path):
    """JSONファイルから評価用候補リストを読み込む"""
    if not os.path.exists(json_path):
        raise FileNotFoundError(f"JSONファイルが見つかりません: {json_path}")

    with open(json_path, 'r', encoding='utf-8') as f:
        candidate_sets = json.load(f)

    all_record_ids = set()
    if not isinstance(candidate_sets, dict):
        raise TypeError("JSONファイルは辞書形式である必要があります。")
    
    for anchor_id, candidate_ids in candidate_sets.items():
        all_record_ids.add(anchor_id)
        if isinstance(candidate_ids, list):
            all_record_ids.update(candidate_ids)

    print(f"評価セットを読み込みました: {len(candidate_sets)} アンカー")
    return candidate_sets, all_record_ids


def get_record_details_for_prompt(record_id):
    """レコードIDから情報を取得してプロンプト形式で返す"""
    global BIB_DATA
    
    if record_id not in BIB_DATA:
        return f"レコードID {record_id} の情報が見つかりません"
    
    record = BIB_DATA[record_id]
    details = []
    
    for field, value in record.items():
        if field == 'record_id':
            continue
        
        if isinstance(value, str) and value.strip():
            field_name = field.replace('bib1_', '').title()
            details.append(f"{field_name}: {value.strip()}")

    if not details:
        return f"レコードID {record_id} には表示可能な情報フィールドがありません"
    
    return f"Record ID: {record_id}\n" + "\n".join(details)


def get_transitivity_prompt():
    """推移律検証用のプロンプトを返す"""
    system_prompt = """You are an expert at entity matching with logical reasoning capabilities.

Your task involves THREE stages in a single response:

STAGE 1 - PRIMARY SELECTION:
Identify which candidates match the anchor record. Provide reasoning for EACH selection.

STAGE 2 - TRANSITIVITY VERIFICATION:
For each pair of selected records, verify if they match each other.
Check ALL pairs and provide reasoning for EACH comparison.
Identify any transitivity violations (where A≈Anchor and B≈Anchor but A≉B).

STAGE 3 - FINAL DECISION:
Based on transitivity violations, provide your final selection.
Use CONSERVATIVE approach: exclude ALL records involved in ANY violation.
Explain which records were excluded and why.

IMPORTANT: Output your response in valid JSON format ONLY."""

    user_prompt_template = """Anchor Record:
{anchor_record}

Candidate Records:
{candidate_list}

Perform the three-stage analysis and output in this EXACT JSON format:
{{
  "primary_selection": {{
    "selected": [list of candidate numbers],
    "reasoning": {{
      "1": "reason if selected",
      "2": "reason if selected"
    }}
  }},
  "transitivity_verification": {{
    "pairs": [
      {{"pair": [1, 2], "match": true, "reasoning": "explanation"}},
      {{"pair": [1, 3], "match": false, "reasoning": "explanation"}}
    ],
    "violations": [
      {{"records": [2, 3], "description": "why they violate transitivity"}}
    ]
  }},
  "final_decision": {{
    "selected": [final list of candidate numbers],
    "excluded": [list of excluded numbers],
    "reasoning": "overall explanation of exclusions"
  }}
}}

Output ONLY valid JSON. No additional text."""

    return system_prompt, user_prompt_template


def parse_transitivity_response(response_text, max_retries=3):
    """
    LLMの応答をパースして構造化データを抽出
    失敗時はリトライ用にNoneを返す
    """
    try:
        # JSONブロックを探す
        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        if json_match:
            json_str = json_match.group(0)
            data = json.loads(json_str)
            
            # 必須フィールドの確認
            if ('primary_selection' in data and 
                'transitivity_verification' in data and 
                'final_decision' in data):
                return data, None
        
        return None, "JSONフォーマットが不正です"
        
    except json.JSONDecodeError as e:
        return None, f"JSON解析エラー: {e}"
    except Exception as e:
        return None, f"パースエラー: {e}"


async def get_llm_evaluation_with_transitivity_async(
    session, anchor_id, candidate_ids, model_id, ollama_url, data_type
):
    """
    推移律検証を含むLLM評価（1回のリクエストで全段階実行）
    """
    global CACHE_DATA
    
    # キャッシュキー
    sorted_candidate_ids_str = "_".join(sorted(candidate_ids))
    cache_key = f"trans_{anchor_id}_{sorted_candidate_ids_str}_{model_id}_{data_type}"
    
    # キャッシュチェック
    if cache_key in CACHE_DATA:
        return CACHE_DATA[cache_key], None
    
    # アンカーと候補の情報を取得
    anchor_record_details = get_record_details_for_prompt(anchor_id)
    if "見つかりません" in anchor_record_details or "フィールドがありません" in anchor_record_details:
        return None, f"アンカー {anchor_id} の情報取得に失敗"

    candidate_list_str = []
    for i, candidate_id in enumerate(candidate_ids):
        details = get_record_details_for_prompt(candidate_id)
        if "見つかりません" in details or "フィールドがありません" in details:
            return None, f"候補 {candidate_id} の情報取得に失敗"
        candidate_list_str.append(f"[{i+1}] {details}")
    
    candidate_list_formatted = "\n\n".join(candidate_list_str)

    system_prompt, user_prompt_template = get_transitivity_prompt()
    user_prompt = user_prompt_template.format(
        anchor_record=anchor_record_details,
        candidate_list=candidate_list_formatted
    )
    
    # リトライループ
    for attempt in range(MAX_RETRIES):
        try:
            # Ollama API呼び出し
            payload = {
                "model": model_id,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "stream": False,
                "options": {
                    "temperature": 0.0,
                    "num_predict": 2000  # 長い応答用
                }
            }
            
            async with session.post(
                f"{ollama_url}/api/chat",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=600)
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    return None, f"Ollama API Error: {response.status} - {error_text}"

                result = await response.json()
                response_text = result["message"]["content"].strip()
            
            # レスポンスのパース
            parsed_data, parse_error = parse_transitivity_response(response_text)
            
            if parsed_data:
                # パース成功
                result_data = {
                    "anchor_id": anchor_id,
                    "candidate_ids": candidate_ids,
                    "primary_selection": parsed_data.get("primary_selection", {}),
                    "transitivity_verification": parsed_data.get("transitivity_verification", {}),
                    "final_decision": parsed_data.get("final_decision", {}),
                    "llm_raw_response": response_text,
                    "attempt": attempt + 1
                }
                
                # キャッシュに保存
                CACHE_DATA[cache_key] = result_data
                return result_data, None
            
            # パース失敗、リトライ
            if attempt < MAX_RETRIES - 1:
                await asyncio.sleep(1)  # 1秒待機
                continue
            else:
                # 最終リトライも失敗
                return None, f"パース失敗（{MAX_RETRIES}回試行）: {parse_error}"
                
        except Exception as e:
            if attempt < MAX_RETRIES - 1:
                await asyncio.sleep(1)
                continue
            else:
                error_msg = f"API呼び出しエラー: {type(e).__name__} - {e}"
                return None, error_msg
    
    return None, "最大リトライ回数に達しました"


async def evaluate_with_transitivity_async(
    model_id, candidate_sets, all_record_ids_in_candidates,
    ollama_url, data_type
):
    """推移律検証を含む評価を実行"""
    results = []
    errors = []
    
    print(f"\nモデル '{model_id}' で推移律検証評価を開始...")
    
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)

    async with aiohttp.ClientSession() as session:
        async def evaluate_single_anchor(anchor_info):
            async with semaphore:
                anchor_id, candidate_ids, index = anchor_info
                
                # LLM評価実行
                result_data, error_msg = await get_llm_evaluation_with_transitivity_async(
                    session, anchor_id, candidate_ids, model_id, ollama_url, data_type
                )
                
                if error_msg:
                    return {
                        'index': index,
                        'anchor_id': anchor_id,
                        'error': error_msg,
                        'is_valid_result': False
                    }
                
                return {
                    'index': index,
                    'anchor_id': anchor_id,
                    'result_data': result_data,
                    'error': None,
                    'is_valid_result': True
                }

        anchor_info_list = [
            (anchor_id, cands, i)
            for i, (anchor_id, cands) in enumerate(candidate_sets.items())
        ]
        
        batch_size = MAX_CONCURRENT_REQUESTS * 2
        
        desc = f"評価中 ({model_id})"
        with tqdm(total=len(anchor_info_list), desc=desc,
                  unit="アンカー", leave=True, ncols=100) as pbar:
            for i in range(0, len(anchor_info_list), batch_size):
                batch = anchor_info_list[i:i + batch_size]
                
                tasks = [evaluate_single_anchor(info) for info in batch]
                batch_results = await asyncio.gather(*tasks, return_exceptions=True)
                
                for result in batch_results:
                    pbar.update(1)
                    if isinstance(result, Exception):
                        continue
                    
                    if not result.get('is_valid_result', False):
                        if result.get('error'):
                            errors.append((result['anchor_id'], result['error']))
                            pbar.write(f"エラー: {result['anchor_id']} - {result['error']}")
                        continue
                    
                    results.append(result['result_data'])
                
                if len(errors) > 0:
                    pbar.set_postfix_str(f"エラー: {len(errors)}件")
                
                if i % (batch_size * 3) == 0:
                    save_cache(pbar)
    
    print(f"評価完了。成功: {len(results)}件、エラー: {len(errors)}件")
    
    return {
        "results": results,
        "errors": errors
    }


def calculate_metrics_from_results(results):
    """
    推移律検証結果から評価指標を計算
    
    Returns:
        dict: 一次選択と最終選択の両方の評価指標
    """
    # 一次選択の評価
    primary_predictions = []
    primary_ground_truths = []
    primary_positive_pairs = []
    
    # 最終選択の評価
    final_predictions = []
    final_ground_truths = []
    final_positive_pairs = []
    
    # 推移律違反の統計
    total_violations = 0
    total_excluded = 0
    
    for result in results:
        anchor_id = result['anchor_id']
        candidate_ids = result['candidate_ids']
        
        # 一次選択と最終選択を取得（整数に変換）
        primary_selected_raw = result.get('primary_selection', {}).get('selected', [])
        final_selected_raw = result.get('final_decision', {}).get('selected', [])
        
        # 整数に変換（文字列の場合も対応）
        primary_selected = [int(x) if isinstance(x, str) else x for x in primary_selected_raw]
        final_selected = [int(x) if isinstance(x, str) else x for x in final_selected_raw]
        
        # 正解の取得
        anchor_gt_cluster = GROUND_TRUTH_CLUSTERS.get(anchor_id)
        true_match_indices = set()
        
        if anchor_gt_cluster and not anchor_gt_cluster.startswith("gt_orphan_"):
            for i, cand_id in enumerate(candidate_ids):
                cand_gt_cluster = GROUND_TRUTH_CLUSTERS.get(cand_id)
                if cand_gt_cluster and anchor_gt_cluster == cand_gt_cluster:
                    true_match_indices.add(i + 1)  # 1-based
        
        # 一次選択の評価
        has_true_match = len(true_match_indices) > 0
        primary_found_match = any(idx in true_match_indices for idx in primary_selected)
        primary_ground_truths.append(has_true_match)
        primary_predictions.append(primary_found_match)
        
        # 一次選択のペア収集
        for idx in primary_selected:
            if 1 <= idx <= len(candidate_ids):
                cand_id = candidate_ids[idx - 1]
                pair = tuple(sorted((anchor_id, cand_id)))
                primary_positive_pairs.append(pair)
        
        # 最終選択の評価
        final_found_match = any(idx in true_match_indices for idx in final_selected)
        final_ground_truths.append(has_true_match)
        final_predictions.append(final_found_match)
        
        # 最終選択のペア収集
        for idx in final_selected:
            if 1 <= idx <= len(candidate_ids):
                cand_id = candidate_ids[idx - 1]
                pair = tuple(sorted((anchor_id, cand_id)))
                final_positive_pairs.append(pair)
        
        # 推移律違反の統計
        violations = result.get('transitivity_verification', {}).get('violations', [])
        if violations:
            total_violations += 1
            excluded = result.get('final_decision', {}).get('excluded', [])
            total_excluded += len(excluded)
    
    # 評価指標の計算
    def calc_metrics(ground_truths, predictions, name):
        tp = sum(p and g for p, g in zip(predictions, ground_truths))
        fn = sum(not p and g for p, g in zip(predictions, ground_truths))
        fp = sum(p and not g for p, g in zip(predictions, ground_truths))
        tn = sum(not p and not g for p, g in zip(predictions, ground_truths))
        
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        f1 = (2 * precision * recall / (precision + recall) 
              if (precision + recall) > 0 else 0)
        
        return {
            'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn,
            'precision': precision, 'recall': recall, 'f1_score': f1
        }
    
    primary_metrics = calc_metrics(primary_ground_truths, primary_predictions, "Primary")
    final_metrics = calc_metrics(final_ground_truths, final_predictions, "Final")
    
    return {
        'primary_metrics': primary_metrics,
        'final_metrics': final_metrics,
        'primary_positive_pairs': list(set(primary_positive_pairs)),
        'final_positive_pairs': list(set(final_positive_pairs)),
        'violation_stats': {
            'total_violations': total_violations,
            'total_excluded': total_excluded,
            'violation_rate': total_violations / len(results) if results else 0
        }
    }


def form_predicted_clusters(positive_pairs, all_record_ids):
    """予測されたペアからクラスタを形成"""
    graph = nx.Graph()
    graph.add_nodes_from(all_record_ids)
    graph.add_edges_from(positive_pairs)
    
    predicted_cluster_map = {}
    cluster_label_counter = 0
    for component_nodes in nx.connected_components(graph):
        for node in component_nodes:
            predicted_cluster_map[node] = cluster_label_counter
        cluster_label_counter += 1
    
    for record_id in all_record_ids:
        if record_id not in predicted_cluster_map:
            predicted_cluster_map[record_id] = cluster_label_counter
            cluster_label_counter += 1
    
    return predicted_cluster_map


def calculate_clustering_metrics(true_cluster_map, pred_cluster_map, all_record_ids):
    """クラスタリング評価指標を計算"""
    true_labels = [
        true_cluster_map.get(rid, f"missing_gt_{rid}")
        for rid in all_record_ids
    ]
    pred_labels = [pred_cluster_map.get(rid, -1) for rid in all_record_ids]
    
    ari = adjusted_rand_score(true_labels, pred_labels)
    nmi = normalized_mutual_info_score(true_labels, pred_labels)
    homogeneity, completeness, v_measure = (
        homogeneity_completeness_v_measure(true_labels, pred_labels)
    )
    
    return {
        "ari": ari, "nmi": nmi, "homogeneity": homogeneity,
        "completeness": completeness, "v_measure": v_measure
    }


async def main(args):
    # データ読み込み
    load_cache()
    load_bib_data_and_gt_clusters(args.ground_truth_yaml)
    
    candidate_sets, all_record_ids_in_candidates = (
        load_evaluation_candidates(args.candidates_json)
    )
    all_record_ids_list = sorted(list(all_record_ids_in_candidates))
    
    print("\n===== 推移律検証評価 =====")
    print(f"モデル: {args.model}")
    print(f"Ollama URL: {args.ollama_url}")
    print(f"データタイプ: {args.data_type}")
    
    # 評価実行
    start_time = time.time()
    evaluation_results = await evaluate_with_transitivity_async(
        args.model, candidate_sets, all_record_ids_in_candidates,
        args.ollama_url, args.data_type
    )
    end_time = time.time()
    
    # 結果の保存
    output_dir = os.path.join(
        os.path.dirname(os.path.dirname(args.candidates_json)),
        "evaluation_results"
    )
    os.makedirs(output_dir, exist_ok=True)
    
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    model_sanitized = args.model.replace(':', '_')
    results_file = os.path.join(
        output_dir,
        f"transitivity_eval_{model_sanitized}_{timestamp}.jsonl"
    )
    
    # JSONL形式で保存（1行1アンカー）
    with open(results_file, 'w', encoding='utf-8') as f:
        for result in evaluation_results['results']:
            f.write(json.dumps(result, ensure_ascii=False) + '\n')
    
    print(f"\n結果を保存しました: {results_file}")
    print(f"処理時間: {end_time - start_time:.2f}秒")
    
    # 評価指標の計算
    print("\n===== 評価指標の計算中 =====")
    metrics = calculate_metrics_from_results(evaluation_results['results'])
    
    # 一次選択の指標表示
    print("\n--- 一次選択（推移律検証前）---")
    pm = metrics['primary_metrics']
    print(f"  TP: {pm['tp']}, FP: {pm['fp']}, FN: {pm['fn']}, TN: {pm['tn']}")
    print(f"  Precision: {pm['precision']:.4f}")
    print(f"  Recall: {pm['recall']:.4f}")
    print(f"  F1 Score: {pm['f1_score']:.4f}")
    
    # 最終選択の指標表示
    print("\n--- 最終選択（推移律検証後）---")
    fm = metrics['final_metrics']
    print(f"  TP: {fm['tp']}, FP: {fm['fp']}, FN: {fm['fn']}, TN: {fm['tn']}")
    print(f"  Precision: {fm['precision']:.4f}")
    print(f"  Recall: {fm['recall']:.4f}")
    print(f"  F1 Score: {fm['f1_score']:.4f}")
    
    # 推移律違反の統計
    print("\n--- 推移律違反の統計 ---")
    vs = metrics['violation_stats']
    print(f"  違反検出数: {vs['total_violations']}アンカー ({vs['violation_rate']*100:.1f}%)")
    print(f"  除外レコード数: {vs['total_excluded']}")
    
    # クラスタリング評価
    print("\n--- クラスタリング評価（一次選択）---")
    primary_clusters = form_predicted_clusters(
        metrics['primary_positive_pairs'], all_record_ids_list
    )
    primary_clustering = calculate_clustering_metrics(
        GROUND_TRUTH_CLUSTERS, primary_clusters, all_record_ids_list
    )
    print(f"  ARI: {primary_clustering['ari']:.4f}")
    print(f"  NMI: {primary_clustering['nmi']:.4f}")
    print(f"  V-measure: {primary_clustering['v_measure']:.4f}")
    
    print("\n--- クラスタリング評価（最終選択）---")
    final_clusters = form_predicted_clusters(
        metrics['final_positive_pairs'], all_record_ids_list
    )
    final_clustering = calculate_clustering_metrics(
        GROUND_TRUTH_CLUSTERS, final_clusters, all_record_ids_list
    )
    print(f"  ARI: {final_clustering['ari']:.4f}")
    print(f"  NMI: {final_clustering['nmi']:.4f}")
    print(f"  V-measure: {final_clustering['v_measure']:.4f}")
    
    # 全ペア推論評価
    print("\n===== 全ペア推論評価 =====")
    all_record_ids_global = sorted(list(BIB_DATA.keys()))
    
    # 全ペア推論評価用の指標を初期化
    pairwise_metrics_all_primary = {}
    pairwise_metrics_all_final = {}
    
    if len(all_record_ids_global) >= 2:
        # 一次選択と最終選択のクラスタを全レコードに対して形成
        pred_clusters_all_scope_primary = form_predicted_clusters(
            metrics['primary_positive_pairs'], all_record_ids_global
        )
        pred_clusters_all_scope_final = form_predicted_clusters(
            metrics['final_positive_pairs'], all_record_ids_global
        )
        
        all_pairs_true_labels = []
        all_pairs_pred_labels_primary = []
        all_pairs_pred_labels_final = []
        
        num_total_pairs = (
            len(all_record_ids_global) * (len(all_record_ids_global) - 1) // 2
        )
        print(
            f"全ペア推論評価: {len(all_record_ids_global)}C2 = "
            f"{num_total_pairs} ペアのラベルを生成中..."
        )
        
        # 全ペア推論用の進捗バー
        pair_combinations = list(
            itertools.combinations(all_record_ids_global, 2)
        )
        desc = "全ペア推論"
        for r_id1, r_id2 in tqdm(pair_combinations, desc=desc,
                                 unit="ペア", leave=True, ncols=100):
            # 正解ラベル
            gt_c1 = GROUND_TRUTH_CLUSTERS.get(str(r_id1))
            gt_c2 = GROUND_TRUTH_CLUSTERS.get(str(r_id2))
            is_truly_similar = (
                gt_c1 is not None and gt_c2 is not None and
                not str(gt_c1).startswith("gt_orphan_") and
                not str(gt_c2).startswith("gt_orphan_") and
                str(gt_c1) == str(gt_c2)
            )
            all_pairs_true_labels.append(is_truly_similar)
            
            # 一次選択の予測ラベル
            pred_c1_p = pred_clusters_all_scope_primary.get(str(r_id1))
            pred_c2_p = pred_clusters_all_scope_primary.get(str(r_id2))
            pred_p_similar = (pred_c1_p is not None and pred_c1_p == pred_c2_p)
            all_pairs_pred_labels_primary.append(pred_p_similar)
            
            # 最終選択の予測ラベル
            pred_c1_f = pred_clusters_all_scope_final.get(str(r_id1))
            pred_c2_f = pred_clusters_all_scope_final.get(str(r_id2))
            pred_f_similar = (pred_c1_f is not None and pred_c1_f == pred_c2_f)
            all_pairs_pred_labels_final.append(pred_f_similar)
        
        # 全ペア推論の評価指標を計算
        def calc_all_pairs_metrics(ground_truths, predictions):
            tp = sum(p and g for p, g in zip(predictions, ground_truths))
            fn = sum(not p and g for p, g in zip(predictions, ground_truths))
            fp = sum(p and not g for p, g in zip(predictions, ground_truths))
            tn = sum(not p and not g for p, g in zip(predictions, ground_truths))
            
            precision = tp / (tp + fp) if (tp + fp) > 0 else 0
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0
            f1 = (2 * precision * recall / (precision + recall) 
                  if (precision + recall) > 0 else 0)
            
            return {
                'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn,
                'precision': precision, 'recall': recall, 'f1_score': f1
            }
        
        pairwise_metrics_all_primary = calc_all_pairs_metrics(
            all_pairs_true_labels, all_pairs_pred_labels_primary
        )
        pairwise_metrics_all_final = calc_all_pairs_metrics(
            all_pairs_true_labels, all_pairs_pred_labels_final
        )
        
        print("\n--- 全ペア推論（一次選択）---")
        pap = pairwise_metrics_all_primary
        print(f"  TP: {pap['tp']}, FP: {pap['fp']}, FN: {pap['fn']}, TN: {pap['tn']}")
        print(f"  Precision: {pap['precision']:.4f}")
        print(f"  Recall: {pap['recall']:.4f}")
        print(f"  F1 Score: {pap['f1_score']:.4f}")
        
        print("\n--- 全ペア推論（最終選択）---")
        paf = pairwise_metrics_all_final
        print(f"  TP: {paf['tp']}, FP: {paf['fp']}, FN: {paf['fn']}, TN: {paf['tn']}")
        print(f"  Precision: {paf['precision']:.4f}")
        print(f"  Recall: {paf['recall']:.4f}")
        print(f"  F1 Score: {paf['f1_score']:.4f}")
    else:
        pairwise_metrics_all_primary = {
            'tp': 0, 'fp': 0, 'fn': 0, 'tn': 0,
            'precision': 0, 'recall': 0, 'f1_score': 0
        }
        pairwise_metrics_all_final = {
            'tp': 0, 'fp': 0, 'fn': 0, 'tn': 0,
            'precision': 0, 'recall': 0, 'f1_score': 0
        }
        print("レコード数が不足しているため、全ペア推論評価をスキップします。")
    
    # テキストレポートの生成
    report_file = os.path.join(
        output_dir,
        f"transitivity_eval_{model_sanitized}_{timestamp}_report.txt"
    )
    
    report_content = f"""# 推移律検証評価レポート
日付: {time.strftime("%Y-%m-%d %H:%M:%S")}

## 評価対象
- データ: {args.ground_truth_yaml}
- 候補リスト: {args.candidates_json} ({len(candidate_sets)} アンカー)
- 全レコード数: {len(all_record_ids_global)}
- モデル: {args.model}
- Ollama URL: {args.ollama_url}

## 処理時間
- 評価時間: {end_time - start_time:.2f}秒
- 平均処理時間: {(end_time - start_time) / len(candidate_sets) if len(candidate_sets) > 0 else 0:.3f}秒/アンカー

## 一次選択（推移律検証前）
### 混合行列
    予測      |  Predicted: Yes | Predicted: No
  ------------|-----------------|-----------------
  GT: Yes     | TP: {pm['tp']:<12d} | FN: {pm['fn']:<12d}
  GT: No      | FP: {pm['fp']:<12d} | TN: {pm['tn']:<12d}

### 評価指標
- Precision: {pm['precision']:.4f}
- Recall: {pm['recall']:.4f}
- F1 Score: {pm['f1_score']:.4f}

### クラスタリング評価
- ARI: {primary_clustering['ari']:.4f}
- NMI: {primary_clustering['nmi']:.4f}
- Homogeneity: {primary_clustering['homogeneity']:.4f}
- Completeness: {primary_clustering['completeness']:.4f}
- V-measure: {primary_clustering['v_measure']:.4f}

## 最終選択（推移律検証後）
### 混合行列
    予測      |  Predicted: Yes | Predicted: No
  ------------|-----------------|-----------------
  GT: Yes     | TP: {fm['tp']:<12d} | FN: {fm['fn']:<12d}
  GT: No      | FP: {fm['fp']:<12d} | TN: {fm['tn']:<12d}

### 評価指標
- Precision: {fm['precision']:.4f}
- Recall: {fm['recall']:.4f}
- F1 Score: {fm['f1_score']:.4f}

### クラスタリング評価
- ARI: {final_clustering['ari']:.4f}
- NMI: {final_clustering['nmi']:.4f}
- Homogeneity: {final_clustering['homogeneity']:.4f}
- Completeness: {final_clustering['completeness']:.4f}
- V-measure: {final_clustering['v_measure']:.4f}

## 全ペア推論評価
### 一次選択（推移律検証前）
- 混合行列:
    予測ラベル     |  Predicted: Positive | Predicted: Negative
  ----------------|----------------------|----------------------
  Actual: Positive  | TP: {pairwise_metrics_all_primary['tp']:<18d} | FN: {pairwise_metrics_all_primary['fn']:<18d}
  Actual: Negative  | FP: {pairwise_metrics_all_primary['fp']:<18d} | TN: {pairwise_metrics_all_primary['tn']:<18d}
- Precision: {pairwise_metrics_all_primary['precision']:.4f}
- Recall: {pairwise_metrics_all_primary['recall']:.4f}
- F1 Score: {pairwise_metrics_all_primary['f1_score']:.4f}

### 最終選択（推移律検証後）
- 混合行列:
    予測ラベル     |  Predicted: Positive | Predicted: Negative
  ----------------|----------------------|----------------------
  Actual: Positive  | TP: {pairwise_metrics_all_final['tp']:<18d} | FN: {pairwise_metrics_all_final['fn']:<18d}
  Actual: Negative  | FP: {pairwise_metrics_all_final['fp']:<18d} | TN: {pairwise_metrics_all_final['tn']:<18d}
- Precision: {pairwise_metrics_all_final['precision']:.4f}
- Recall: {pairwise_metrics_all_final['recall']:.4f}
- F1 Score: {pairwise_metrics_all_final['f1_score']:.4f}

## 推移律違反の統計
- 違反検出数: {vs['total_violations']}アンカー ({vs['violation_rate']*100:.1f}%)
- 除外レコード数: {vs['total_excluded']}
- 違反あたり平均除外数: {vs['total_excluded'] / vs['total_violations'] if vs['total_violations'] > 0 else 0:.2f}

## 改善度（一次選択 → 最終選択）
### Selecting戦略
- Precision改善: {fm['precision'] - pm['precision']:+.4f}
- Recall改善: {fm['recall'] - pm['recall']:+.4f}
- F1 Score改善: {fm['f1_score'] - pm['f1_score']:+.4f}

### クラスタリング
- ARI改善: {final_clustering['ari'] - primary_clustering['ari']:+.4f}
- NMI改善: {final_clustering['nmi'] - primary_clustering['nmi']:+.4f}
- V-measure改善: {final_clustering['v_measure'] - primary_clustering['v_measure']:+.4f}

### 全ペア推論
- Precision改善: {pairwise_metrics_all_final['precision'] - pairwise_metrics_all_primary['precision']:+.4f}
- Recall改善: {pairwise_metrics_all_final['recall'] - pairwise_metrics_all_primary['recall']:+.4f}
- F1 Score改善: {pairwise_metrics_all_final['f1_score'] - pairwise_metrics_all_primary['f1_score']:+.4f}

## エラー統計
- エラー数: {len(evaluation_results['errors'])}件
"""
    
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report_content)
    
    print(f"\nレポートを保存しました: {report_file}")
    
    # キャッシュ保存
    save_cache()
    
    print("\n===== 評価完了 =====")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="推移律検証を含むSelecting戦略評価スクリプト"
    )
    parser.add_argument(
        "--candidates_json", required=True,
        help="評価候補のJSONファイルパス"
    )
    parser.add_argument(
        "--ground_truth_yaml", required=True,
        help="正解データのYAMLファイルパス"
    )
    parser.add_argument(
        "--data_type", type=str, required=True,
        choices=["bib", "music", "person", "walmart_amazon_product", "wdc_product"],
        help="評価対象のデータの種類"
    )
    parser.add_argument(
        "--model", type=str, default=DEFAULT_MODEL,
        help=f"使用するモデル。デフォルト: {DEFAULT_MODEL}"
    )
    parser.add_argument(
        "--ollama_url", type=str, default=DEFAULT_OLLAMA_URL,
        help=f"Ollama サーバーのURL。デフォルト: {DEFAULT_OLLAMA_URL}"
    )
    parser.add_argument(
        "--max_concurrent", type=int, default=5,
        help="最大同時リクエスト数"
    )
    
    args = parser.parse_args()
    
    MAX_CONCURRENT_REQUESTS = args.max_concurrent
    
    asyncio.run(main(args))


