#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
クエリオプティマイザー

エンティティマッチングにおける複数戦略の最適化を行います。
Selecting戦略の結果から推移律矛盾を検出し、適応的に修正します。
"""

import asyncio
import aiohttp
import time
import json
import pickle
import yaml
import os
import argparse
import itertools
import re
import networkx as nx
from collections import defaultdict
from sklearn.metrics import (
    adjusted_rand_score,
    normalized_mutual_info_score,
    homogeneity_completeness_v_measure
)
from tqdm.asyncio import tqdm
from tqdm import tqdm as tqdm_sync

# --- グローバル変数 ---
BIB_DATA = {}
GROUND_TRUTH_CLUSTERS = {}
CACHE_DATA = {}
CACHE_FILE = "query_optimizer_cache.pkl"

# デフォルト設定
DEFAULT_OLLAMA_URL = "http://localhost:11434"
DEFAULT_MODEL = "llama3.1:8b"
MAX_CONCURRENT_REQUESTS = 5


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


def load_selecting_results(jsonl_path):
    """Selecting戦略の結果JSONLファイルを読み込む"""
    if not os.path.exists(jsonl_path):
        raise FileNotFoundError(f"JSONLファイルが見つかりません: {jsonl_path}")
    
    results = []
    with open(jsonl_path, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                results.append(json.loads(line))
    
    print(f"Selecting結果を読み込みました: {len(results)} アンカー")
    return results


def load_knn_graph(json_path):
    """KNNグラフJSONファイルを読み込む"""
    if not os.path.exists(json_path):
        raise FileNotFoundError(f"JSONファイルが見つかりません: {json_path}")
    
    with open(json_path, 'r', encoding='utf-8') as f:
        knn_graph = json.load(f)
    
    print(f"KNNグラフを読み込みました: {len(knn_graph)} アンカー")
    return knn_graph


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


def build_global_graph_from_selecting(selecting_results):
    """Selecting結果からグローバルグラフを構築"""
    graph = nx.Graph()
    positive_pairs = set()
    
    for result in selecting_results:
        anchor_id = result['anchor_id']
        candidate_ids = result['candidate_ids']
        
        # primary_selectionから選択されたインデックスを取得（推移律検証前の一次選択）
        final_selected_raw = result.get('primary_selection', {}).get('selected', [])
        # 整数に変換（文字列の場合も対応）
        final_selected = [int(x) if isinstance(x, str) else x for x in final_selected_raw]
        
        for idx in final_selected:
            if 1 <= idx <= len(candidate_ids):
                candidate_id = candidate_ids[idx - 1]
                pair = tuple(sorted([anchor_id, candidate_id]))
                positive_pairs.add(pair)
                graph.add_edge(anchor_id, candidate_id)
    
    return graph, positive_pairs


def detect_violations_from_selecting(selecting_results):
    """
    Selecting結果から推移律矛盾を検出
    detect_inconsistent_triangles.pyのロジックを参考に実装
    """
    print("\n=== 推移律矛盾の検出 ===")
    
    # グラフ構築
    graph, positive_pairs = build_global_graph_from_selecting(selecting_results)
    
    # 隣接リストを構築
    adj = defaultdict(set)
    for id1, id2 in positive_pairs:
        adj[id1].add(id2)
        adj[id2].add(id1)
    
    violations = []
    all_nodes = sorted(list(graph.nodes()))
    
    print(f"ノード数: {len(all_nodes)}, エッジ数: {len(positive_pairs)}")
    print("三角形の列挙と矛盾検出を開始...")
    
    # 三角形を列挙して矛盾を検出
    triangles_checked = 0
    for u_node in tqdm_sync(all_nodes, desc="矛盾検出中", unit="ノード"):
        u_neighbors = list(adj[u_node])
        for i in range(len(u_neighbors)):
            for j in range(i + 1, len(u_neighbors)):
                v_node = u_neighbors[i]
                w_node = u_neighbors[j]
                
                # u-v, u-wはエッジがある（uの隣接ノード）
                # v-wのエッジをチェック
                triangles_checked += 1
                
                # v-wにエッジがない場合、推移律違反
                if w_node not in adj[v_node]:
                    # 矛盾を検出: u≈v, u≈w だが v≉w
                    triangle = tuple(sorted([u_node, v_node, w_node]))
                    
                    # 正解情報を取得
                    gt_u = GROUND_TRUTH_CLUSTERS.get(u_node)
                    gt_v = GROUND_TRUTH_CLUSTERS.get(v_node)
                    gt_w = GROUND_TRUTH_CLUSTERS.get(w_node)
                    
                    # 矛盾の深刻度を計算（正解との整合性）
                    severity = 0
                    if gt_u and gt_v and gt_w:
                        # 正解が全て同じクラスタなら深刻
                        if gt_u == gt_v == gt_w and not gt_u.startswith("gt_orphan_"):
                            severity = 3  # 本来3つとも同じはずだが1つ欠けている
                        elif (gt_u == gt_v or gt_v == gt_w or gt_u == gt_w):
                            severity = 2  # 一部が正しい
                        else:
                            severity = 1  # 矛盾が正解と一致している可能性
                    
                    violations.append({
                        'type': 'triad',
                        'records': [u_node, v_node, w_node],
                        'missing_edge': (v_node, w_node),
                        'triangle': triangle,
                        'severity': severity,
                        'gt_clusters': {'u': gt_u, 'v': gt_v, 'w': gt_w}
                    })
    
    print(f"三角形チェック数: {triangles_checked}")
    print(f"検出された矛盾: {len(violations)} 箇所")
    
    # 重複削除
    unique_violations = {}
    for v in violations:
        key = v['triangle']
        if key not in unique_violations or v['severity'] > unique_violations[key]['severity']:
            unique_violations[key] = v
    
    violations_list = list(unique_violations.values())
    # 深刻度順にソート
    violations_list.sort(key=lambda x: x['severity'], reverse=True)
    
    print(f"ユニークな矛盾: {len(violations_list)} 箇所")
    
    return violations_list


async def execute_three_way_comparison_async(
    session, rec_a, rec_b, rec_c, model_id, ollama_url
):
    """
    3レコード同時比較を実行（新規実装）
    A, B, C の3レコードを同時に渡して、3ペアの関係を一度に判定
    """
    global CACHE_DATA
    
    # キャッシュキー
    sorted_recs = tuple(sorted([rec_a, rec_b, rec_c]))
    cache_key = f"three_way_{sorted_recs[0]}_{sorted_recs[1]}_{sorted_recs[2]}_{model_id}"
    
    if cache_key in CACHE_DATA:
        return CACHE_DATA[cache_key], None
    
    # レコード情報取得
    rec_a_details = get_record_details_for_prompt(rec_a)
    rec_b_details = get_record_details_for_prompt(rec_b)
    rec_c_details = get_record_details_for_prompt(rec_c)
    
    system_prompt = """You are an expert at entity matching with logical consistency.

Given three records (A, B, C), determine which pairs match:
- Does A match B?
- Does B match C?
- Does A match C?

CRITICAL: Ensure transitivity consistency.
If A≈B and B≈C, then A≈C MUST also be true.
If any pair doesn't match, ensure the result is logically consistent.

Output in JSON format ONLY:
{
  "AB": true/false,
  "BC": true/false,
  "AC": true/false,
  "reasoning": "explanation",
  "is_transitive_consistent": true/false
}"""

    user_prompt = f"""Record A:
{rec_a_details}

Record B:
{rec_b_details}

Record C:
{rec_c_details}

Determine all three pairwise relationships. Output ONLY valid JSON."""

    try:
        payload = {
            "model": model_id,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "stream": False,
            "options": {
                "temperature": 0.0,
                "num_predict": 500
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
        
        # JSONパース
        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        if json_match:
            json_str = json_match.group(0)
            data = json.loads(json_str)
            
            # 結果の構造化
            result_data = {
                'records': [rec_a, rec_b, rec_c],
                'AB': data.get('AB', False),
                'BC': data.get('BC', False),
                'AC': data.get('AC', False),
                'reasoning': data.get('reasoning', ''),
                'is_consistent': data.get('is_transitive_consistent', True),
                'raw_response': response_text
            }
            
            CACHE_DATA[cache_key] = result_data
            return result_data, None
        else:
            return None, "JSONフォーマットが不正です"
    
    except Exception as e:
        return None, f"API呼び出しエラー: {type(e).__name__} - {e}"


async def execute_pairwise_comparison_async(
    session, rec_1, rec_2, model_id, ollama_url
):
    """ペアワイズ比較を実行"""
    global CACHE_DATA
    
    # キャッシュキー
    sorted_recs = tuple(sorted([rec_1, rec_2]))
    cache_key = f"pairwise_{sorted_recs[0]}_{sorted_recs[1]}_{model_id}"
    
    if cache_key in CACHE_DATA:
        return CACHE_DATA[cache_key], None
    
    rec_1_details = get_record_details_for_prompt(rec_1)
    rec_2_details = get_record_details_for_prompt(rec_2)
    
    system_prompt = """You are an expert at entity matching.
Determine if two records refer to the same entity.
Answer 'Yes' or 'No' and provide a confidence score (0.0-1.0).

Format:
Answer: [Yes/No]
Confidence Score: [0.0-1.0]
Reasoning: [explanation]"""

    user_prompt = f"""Record 1:
{rec_1_details}

Record 2:
{rec_2_details}

Do these refer to the same entity?"""

    try:
        payload = {
            "model": model_id,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "stream": False,
            "options": {
                "temperature": 0.0,
                "num_predict": 200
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
        
        # レスポンスパース
        is_match = 'yes' in response_text.lower()[:100]
        score_match = re.search(r'confidence\s*score\s*:\s*([\d.]+)', response_text, re.IGNORECASE)
        score = float(score_match.group(1)) if score_match else (0.8 if is_match else 0.2)
        
        result_data = {
            'records': [rec_1, rec_2],
            'is_match': is_match,
            'score': score,
            'raw_response': response_text
        }
        
        CACHE_DATA[cache_key] = result_data
        return result_data, None
    
    except Exception as e:
        return None, f"API呼び出しエラー: {type(e).__name__} - {e}"


async def execute_adaptive_corrections(
    violations, model_id, ollama_url, max_corrections=None
):
    """適応的に矛盾を修正"""
    print(f"\n=== 適応的修正の実行 ===")
    
    if max_corrections:
        violations = violations[:max_corrections]
        print(f"修正対象: {len(violations)} 箇所（制限あり）")
    else:
        print(f"修正対象: {len(violations)} 箇所")
    
    corrections = []
    stats = {
        'three_way_queries': 0,
        'pairwise_queries': 0,
        'three_way_time': 0,
        'pairwise_time': 0
    }
    
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)
    
    async with aiohttp.ClientSession() as session:
        async def correct_single_violation(violation):
            async with semaphore:
                if violation['type'] == 'triad':
                    start_time = time.time()
                    rec_a, rec_b, rec_c = violation['records']
                    result, error = await execute_three_way_comparison_async(
                        session, rec_a, rec_b, rec_c, model_id, ollama_url
                    )
                    end_time = time.time()
                    
                    if error:
                        return {'violation': violation, 'error': error, 'type': 'three_way'}
                    
                    return {
                        'violation': violation,
                        'result': result,
                        'type': 'three_way',
                        'time': end_time - start_time,
                        'error': None
                    }
        
        desc = "矛盾修正中"
        tasks = [correct_single_violation(v) for v in violations]
        
        for coro in tqdm.as_completed(tasks, total=len(tasks), desc=desc, unit="矛盾"):
            correction = await coro
            if correction:
                corrections.append(correction)
                
                if correction['type'] == 'three_way' and not correction.get('error'):
                    stats['three_way_queries'] += 1
                    stats['three_way_time'] += correction.get('time', 0)
                
                # 定期的にキャッシュ保存
                if len(corrections) % 10 == 0:
                    save_cache()
    
    print(f"修正完了: {len(corrections)} 箇所")
    print(f"  3レコード比較: {stats['three_way_queries']} クエリ ({stats['three_way_time']:.2f}秒)")
    
    return corrections, stats


def integrate_corrections(selecting_results, corrections):
    """修正結果を統合して最終的なポジティブペアを生成"""
    print("\n=== 修正結果の統合 ===")
    
    # 初期のポジティブペアを取得
    initial_pairs = set()
    for result in selecting_results:
        anchor_id = result['anchor_id']
        candidate_ids = result['candidate_ids']
        # primary_selectionを使用（推移律検証前の一次選択）
        final_selected_raw = result.get('primary_selection', {}).get('selected', [])
        # 整数に変換（文字列の場合も対応）
        final_selected = [int(x) if isinstance(x, str) else x for x in final_selected_raw]
        
        for idx in final_selected:
            if 1 <= idx <= len(candidate_ids):
                candidate_id = candidate_ids[idx - 1]
                pair = tuple(sorted([anchor_id, candidate_id]))
                initial_pairs.add(pair)
    
    print(f"初期ペア数: {len(initial_pairs)}")
    
    # 修正を適用
    pairs_to_add = set()
    pairs_to_remove = set()
    
    for correction in corrections:
        if correction.get('error') or correction['type'] != 'three_way':
            continue
        
        result = correction['result']
        rec_a, rec_b, rec_c = result['records']
        
        # 3つのペアの状態を確認
        pair_ab = tuple(sorted([rec_a, rec_b]))
        pair_bc = tuple(sorted([rec_b, rec_c]))
        pair_ac = tuple(sorted([rec_a, rec_c]))
        
        # 修正結果に基づいてペアを追加/削除
        if result['AB']:
            pairs_to_add.add(pair_ab)
        else:
            pairs_to_remove.add(pair_ab)
        
        if result['BC']:
            pairs_to_add.add(pair_bc)
        else:
            pairs_to_remove.add(pair_bc)
        
        if result['AC']:
            pairs_to_add.add(pair_ac)
        else:
            pairs_to_remove.add(pair_ac)
    
    # 最終的なペアセットを構築
    final_pairs = (initial_pairs | pairs_to_add) - pairs_to_remove
    
    print(f"追加ペア: {len(pairs_to_add)}")
    print(f"削除ペア: {len(pairs_to_remove)}")
    print(f"最終ペア数: {len(final_pairs)}")
    
    return list(final_pairs)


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


def calculate_pairwise_metrics_from_clusters(pred_cluster_map, all_record_ids):
    """
    クラスタから全ペア推論の評価指標を計算
    推移的閉包を適用: 同じクラスタ内の全ペアを一致とみなす
    """
    predictions = []
    ground_truths = []
    
    # 全ペアを生成して評価
    for r1, r2 in itertools.combinations(sorted(all_record_ids), 2):
        # 正解: 同じ正解クラスタに属するか
        gt_c1 = GROUND_TRUTH_CLUSTERS.get(r1)
        gt_c2 = GROUND_TRUTH_CLUSTERS.get(r2)
        is_true_match = (
            gt_c1 is not None and gt_c2 is not None and
            not gt_c1.startswith("gt_orphan_") and
            not gt_c2.startswith("gt_orphan_") and
            gt_c1 == gt_c2
        )
        ground_truths.append(is_true_match)
        
        # 予測: 同じ予測クラスタに属するか（推移的閉包）
        pred_c1 = pred_cluster_map.get(r1)
        pred_c2 = pred_cluster_map.get(r2)
        is_predicted = (pred_c1 is not None and pred_c1 == pred_c2)
        predictions.append(is_predicted)
    
    # 混合行列を計算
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


def estimate_token_count(record_id):
    """レコードのトークン数を推定（簡易版）"""
    details = get_record_details_for_prompt(record_id)
    # 単純に文字数 / 4 で推定
    return len(details) // 4


def calculate_baseline_cost(all_record_ids):
    """ベースライン（全ペアワイズ）のコストを計算"""
    total_records = len(all_record_ids)
    total_pairs = total_records * (total_records - 1) // 2
    
    # トークン数推定
    avg_tokens_per_record = 200  # デフォルト値
    if len(all_record_ids) > 0:
        sample_size = min(10, len(all_record_ids))
        sample_tokens = [estimate_token_count(rid) for rid in list(all_record_ids)[:sample_size]]
        avg_tokens_per_record = sum(sample_tokens) / len(sample_tokens)
    
    tokens_per_query = avg_tokens_per_record * 2 + 100  # システムプロンプト等
    total_tokens = total_pairs * tokens_per_query
    
    # コスト推定（Ollamaは無料だが、概念的なコスト）
    cost_per_1k_tokens = 0.0001  # 仮想的な単価
    total_cost = (total_tokens / 1000) * cost_per_1k_tokens
    
    # 時間推定（1クエリ0.5秒と仮定、並列度5）
    time_per_query = 0.5
    time_hours = (total_pairs * time_per_query) / MAX_CONCURRENT_REQUESTS / 3600
    
    return {
        'total_pairs': total_pairs,
        'queries': total_pairs,
        'tokens': int(total_tokens),
        'time_hours': time_hours,
        'cost': total_cost
    }


def calculate_actual_cost(selecting_results, corrections_stats, all_record_ids):
    """実際のコストを計算"""
    # フェーズ1（Selecting）
    phase1_queries = len(selecting_results)
    
    avg_candidates = 0
    if selecting_results:
        avg_candidates = sum(len(r['candidate_ids']) for r in selecting_results) / len(selecting_results)
    
    avg_tokens_per_record = 200
    if len(all_record_ids) > 0:
        sample_size = min(10, len(all_record_ids))
        sample_tokens = [estimate_token_count(rid) for rid in list(all_record_ids)[:sample_size]]
        avg_tokens_per_record = sum(sample_tokens) / len(sample_tokens)
    
    phase1_tokens_per_query = avg_tokens_per_record * (1 + avg_candidates) + 200
    phase1_tokens = int(phase1_queries * phase1_tokens_per_query)
    
    # フェーズ2（修正）
    phase2_queries = corrections_stats['three_way_queries'] + corrections_stats['pairwise_queries']
    phase2_tokens_per_query = avg_tokens_per_record * 3 + 200  # 3レコード比較
    phase2_tokens = int(phase2_queries * phase2_tokens_per_query)
    
    total_tokens = phase1_tokens + phase2_tokens
    
    cost_per_1k_tokens = 0.0001
    total_cost = (total_tokens / 1000) * cost_per_1k_tokens
    
    return {
        'phase1_queries': phase1_queries,
        'phase1_tokens': phase1_tokens,
        'phase2_queries': phase2_queries,
        'phase2_tokens': phase2_tokens,
        'total_queries': phase1_queries + phase2_queries,
        'total_tokens': total_tokens,
        'total_cost': total_cost
    }


def count_final_violations(final_positive_pairs):
    """最終的な推移律矛盾をカウント"""
    adj = defaultdict(set)
    for id1, id2 in final_positive_pairs:
        adj[id1].add(id2)
        adj[id2].add(id1)
    
    violation_count = 0
    all_nodes = list(adj.keys())
    
    for u_node in all_nodes:
        u_neighbors = list(adj[u_node])
        for i in range(len(u_neighbors)):
            for j in range(i + 1, len(u_neighbors)):
                v_node = u_neighbors[i]
                w_node = u_neighbors[j]
                
                # v-wにエッジがない場合、推移律違反
                if w_node not in adj[v_node]:
                    violation_count += 1
    
    return violation_count


def generate_comprehensive_report(
    config, selecting_results, violations, corrections, corrections_stats,
    initial_positive_pairs, final_positive_pairs, all_record_ids,
    phase1_time, phase2_time
):
    """詳細レポートを生成"""
    print("\n=== レポート生成中 ===")
    
    # コスト計算
    baseline_cost = calculate_baseline_cost(all_record_ids)
    actual_cost = calculate_actual_cost(selecting_results, corrections_stats, all_record_ids)
    
    # 評価指標計算（修正前）
    print("修正前の評価指標を計算中...")
    pred_clusters_before = form_predicted_clusters(initial_positive_pairs, all_record_ids)
    metrics_before = calculate_pairwise_metrics_from_clusters(pred_clusters_before, all_record_ids)
    
    clustering_before = calculate_clustering_metrics(
        GROUND_TRUTH_CLUSTERS, pred_clusters_before, all_record_ids
    )
    
    # 評価指標計算（修正後）
    print("修正後の評価指標を計算中...")
    pred_clusters_after = form_predicted_clusters(final_positive_pairs, all_record_ids)
    metrics_after = calculate_pairwise_metrics_from_clusters(pred_clusters_after, all_record_ids)
    
    clustering_after = calculate_clustering_metrics(
        GROUND_TRUTH_CLUSTERS, pred_clusters_after, all_record_ids
    )
    
    # 矛盾カウント
    violations_before = len(violations)
    violations_after = count_final_violations(final_positive_pairs)
    
    # 平均候補数
    avg_candidates = sum(len(r['candidate_ids']) for r in selecting_results) / len(selecting_results) if selecting_results else 0
    
    # レポート生成
    report = f"""# クエリオプティマイザー評価レポート
日付: {time.strftime("%Y-%m-%d %H:%M:%S")}

## 評価対象
- データ: {config['ground_truth_yaml']}
- Selectingの結果: {config['selecting_results_path']} ({len(selecting_results)} アンカー)
- 全レコード数: {len(all_record_ids)}
- モデル: {config['model']}
- Ollama URL: {config['ollama_url']}

## 処理時間
- フェーズ1（Selecting）: {phase1_time:.2f}秒 (キャッシュから読み込み)
- フェーズ2（適応的修正）: {phase2_time:.2f}秒
  - 3レコード同時比較: {corrections_stats['three_way_time']:.2f}秒 ({corrections_stats['three_way_queries']}クエリ)
  - ペアワイズ比較: {corrections_stats.get('pairwise_time', 0):.2f}秒 ({corrections_stats.get('pairwise_queries', 0)}クエリ)
- 総処理時間: {phase1_time + phase2_time:.2f}秒

## 戦略使用統計
### Selecting戦略（フェーズ1）
注: primary_selectionを使用（推移律検証前の一次選択結果）
- 実行アンカー数: {len(selecting_results)}
- 平均候補数: {avg_candidates:.1f}
- 検出された一次マッチ数: {len(initial_positive_pairs)}

### 適応的修正（フェーズ2）
- 推移律矛盾検出数: {violations_before}箇所
- 3レコード同時比較: {corrections_stats['three_way_queries']}クエリ ({corrections_stats['three_way_queries']/violations_before*100 if violations_before > 0 else 0:.1f}%)
- ペアワイズ比較: {corrections_stats.get('pairwise_queries', 0)}クエリ

## コスト比較
### ベースライン（全ペアワイズ）
- 総ペア数: {baseline_cost['total_pairs']:,}
- 推定クエリ数: {baseline_cost['queries']:,}
- 推定トークン数: {baseline_cost['tokens']:,} tokens
- 推定時間: {baseline_cost['time_hours']:.2f}時間
- 推定コスト: ${baseline_cost['cost']:.2f}

### 最適化戦略（Selecting + 適応的修正）
- フェーズ1クエリ数: {actual_cost['phase1_queries']:,}
- フェーズ1トークン数: {actual_cost['phase1_tokens']:,} tokens
- フェーズ2クエリ数: {actual_cost['phase2_queries']:,}
- フェーズ2トークン数: {actual_cost['phase2_tokens']:,} tokens
- 総トークン数: {actual_cost['total_tokens']:,} tokens
- 実際の時間: {(phase1_time + phase2_time)/60:.2f}分
- 実際のコスト: ${actual_cost['total_cost']:.2f}

### 削減効果
- クエリ数削減: {baseline_cost['queries']:,} → {actual_cost['total_queries']:,} (削減率: {(1 - actual_cost['total_queries']/baseline_cost['queries'])*100:.1f}%)
- トークン数削減: {baseline_cost['tokens']:,} → {actual_cost['total_tokens']:,} (削減率: {(1 - actual_cost['total_tokens']/baseline_cost['tokens'])*100:.1f}%)
- 時間削減: {baseline_cost['time_hours'] - (phase1_time + phase2_time)/3600:.2f}時間 (削減率: {(1 - (phase1_time + phase2_time)/3600/baseline_cost['time_hours'])*100:.1f}%)
- コスト削減: ${baseline_cost['cost'] - actual_cost['total_cost']:.2f} (削減率: {(1 - actual_cost['total_cost']/baseline_cost['cost'])*100:.1f}%)

## 精度評価（全ペア推論 - クラスタベース）
注1: primary_selection（推移律検証前の一次選択）を使用
注2: 推移的閉包を適用（同じクラスタ内の全ペアを一致とみなす）

### Primary Selection結果（修正前）
- 混合行列:
    予測      |  Predicted: Yes | Predicted: No
  ------------|-----------------|-----------------
  GT: Yes     | TP: {metrics_before['tp']:<12d} | FN: {metrics_before['fn']:<12d}
  GT: No      | FP: {metrics_before['fp']:<12d} | TN: {metrics_before['tn']:<12d}
- 適合率: {metrics_before['precision']:.4f}, 再現率: {metrics_before['recall']:.4f}, F1: {metrics_before['f1_score']:.4f}

### クラスタリング評価（修正前）
- ARI: {clustering_before['ari']:.4f}
- NMI: {clustering_before['nmi']:.4f}
- Homogeneity: {clustering_before['homogeneity']:.4f}
- Completeness: {clustering_before['completeness']:.4f}
- V-measure: {clustering_before['v_measure']:.4f}

### 最終結果（修正後）
- 混合行列:
    予測      |  Predicted: Yes | Predicted: No
  ------------|-----------------|-----------------
  GT: Yes     | TP: {metrics_after['tp']:<12d} | FN: {metrics_after['fn']:<12d}
  GT: No      | FP: {metrics_after['fp']:<12d} | TN: {metrics_after['tn']:<12d}
- 適合率: {metrics_after['precision']:.4f}, 再現率: {metrics_after['recall']:.4f}, F1: {metrics_after['f1_score']:.4f}

### クラスタリング評価（修正後）
- ARI: {clustering_after['ari']:.4f}
- NMI: {clustering_after['nmi']:.4f}
- Homogeneity: {clustering_after['homogeneity']:.4f}
- Completeness: {clustering_after['completeness']:.4f}
- V-measure: {clustering_after['v_measure']:.4f}

## 推移律矛盾の詳細
- 修正前の矛盾数: {violations_before}
- 修正後の矛盾数: {violations_after}
- 矛盾解消率: {(1 - violations_after/violations_before)*100 if violations_before > 0 else 0:.1f}%

## 改善度
- 適合率改善: {metrics_after['precision'] - metrics_before['precision']:+.4f}
- 再現率改善: {metrics_after['recall'] - metrics_before['recall']:+.4f}
- F1スコア改善: {metrics_after['f1_score'] - metrics_before['f1_score']:+.4f}
- ARI改善: {clustering_after['ari'] - clustering_before['ari']:+.4f}
- NMI改善: {clustering_after['nmi'] - clustering_before['nmi']:+.4f}
- V-measure改善: {clustering_after['v_measure'] - clustering_before['v_measure']:+.4f}

## エラー統計
- エラー数: {sum(1 for c in corrections if c.get('error'))}件
"""
    
    return report


async def main(args):
    global MAX_CONCURRENT_REQUESTS
    MAX_CONCURRENT_REQUESTS = args.max_concurrent
    
    # データ読み込み
    print("===== クエリオプティマイザー =====")
    print(f"モデル: {args.model}")
    print(f"Ollama URL: {args.ollama_url}")
    print(f"最大同時リクエスト数: {MAX_CONCURRENT_REQUESTS}")
    
    load_cache()
    load_bib_data_and_gt_clusters(args.ground_truth_yaml)
    
    phase1_start = time.time()
    selecting_results = load_selecting_results(args.selecting_results)
    knn_graph = load_knn_graph(args.knn_graph)
    phase1_time = time.time() - phase1_start
    
    all_record_ids = sorted(list(BIB_DATA.keys()))
    
    # 初期のポジティブペアを抽出
    graph, initial_positive_pairs = build_global_graph_from_selecting(selecting_results)
    initial_positive_pairs = list(initial_positive_pairs)
    
    # 矛盾検出
    violations = detect_violations_from_selecting(selecting_results)
    
    # 適応的修正
    phase2_start = time.time()
    corrections, corrections_stats = await execute_adaptive_corrections(
        violations, args.model, args.ollama_url, args.max_corrections
    )
    phase2_time = time.time() - phase2_start
    
    # 修正結果の統合
    final_positive_pairs = integrate_corrections(selecting_results, corrections)
    
    # レポート生成
    config = {
        'ground_truth_yaml': args.ground_truth_yaml,
        'selecting_results_path': args.selecting_results,
        'knn_graph_path': args.knn_graph,
        'model': args.model,
        'ollama_url': args.ollama_url
    }
    
    report = generate_comprehensive_report(
        config, selecting_results, violations, corrections, corrections_stats,
        initial_positive_pairs, final_positive_pairs, all_record_ids,
        phase1_time, phase2_time
    )
    
    # 出力ディレクトリ作成
    os.makedirs(args.output_dir, exist_ok=True)
    
    # レポート保存
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    model_sanitized = args.model.replace(':', '_').replace('/', '_')
    report_filename = os.path.join(
        args.output_dir,
        f"query_optimizer_{model_sanitized}_{timestamp}_report.txt"
    )
    
    with open(report_filename, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"\nレポートを保存しました: {report_filename}")
    
    # 最終グラフ保存
    final_graph_data = {
        'positive_pairs': [list(p) for p in final_positive_pairs],
        'num_pairs': len(final_positive_pairs),
        'num_records': len(all_record_ids),
        'violations_resolved': len(violations) - count_final_violations(final_positive_pairs)
    }
    
    graph_filename = os.path.join(
        args.output_dir,
        f"query_optimizer_{model_sanitized}_{timestamp}_final_graph.json"
    )
    
    with open(graph_filename, 'w', encoding='utf-8') as f:
        json.dump(final_graph_data, f, ensure_ascii=False, indent=2)
    
    print(f"最終グラフを保存しました: {graph_filename}")
    
    # 修正詳細保存
    corrections_filename = os.path.join(
        args.output_dir,
        f"query_optimizer_{model_sanitized}_{timestamp}_corrections.jsonl"
    )
    
    with open(corrections_filename, 'w', encoding='utf-8') as f:
        for correction in corrections:
            f.write(json.dumps(correction, ensure_ascii=False) + '\n')
    
    print(f"修正詳細を保存しました: {corrections_filename}")
    
    # キャッシュ保存
    save_cache()
    
    print("\n===== 処理完了 =====")
    print(f"総処理時間: {phase1_time + phase2_time:.2f}秒")
    print(f"検出矛盾数: {len(violations)}")
    print(f"修正実行数: {len(corrections)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="エンティティマッチングのクエリオプティマイザー"
    )
    parser.add_argument(
        "--selecting-results", required=True,
        help="Selecting戦略の結果JSONLファイルパス"
    )
    parser.add_argument(
        "--knn-graph", required=True,
        help="KNNグラフJSONファイルパス"
    )
    parser.add_argument(
        "--ground-truth-yaml", required=True,
        help="正解データのYAMLファイルパス"
    )
    parser.add_argument(
        "--data-type", type=str, required=True,
        choices=["bib", "music", "person", "walmart_amazon_product", "wdc_product"],
        help="評価対象のデータの種類"
    )
    parser.add_argument(
        "--model", type=str, default=DEFAULT_MODEL,
        help=f"使用するモデル。デフォルト: {DEFAULT_MODEL}"
    )
    parser.add_argument(
        "--ollama-url", type=str, default=DEFAULT_OLLAMA_URL,
        help=f"Ollama サーバーのURL。デフォルト: {DEFAULT_OLLAMA_URL}"
    )
    parser.add_argument(
        "--output-dir", type=str, default="optimization_results",
        help="出力ディレクトリ"
    )
    parser.add_argument(
        "--max-concurrent", type=int, default=5,
        help="最大同時リクエスト数"
    )
    parser.add_argument(
        "--max-corrections", type=int, default=None,
        help="最大修正数（テスト用）"
    )
    
    args = parser.parse_args()
    
    asyncio.run(main(args))








