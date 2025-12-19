"""
評価結果CSVから矛盾三角形サンプリングでファインチューニングデータを作成するスクリプト

使用例:
    python3 create_finetuning_from_evaluation_results.py \
        --evaluation_csv /path/to/evaluation_details.csv \
        --ground_truth_yaml /path/to/record.yml \
        --output_jsonl /path/to/output.jsonl \
        --data_type bib \
        --num_samples 100 \
        --labeled_pairs_csv /path/to/previous_labeled_pairs.csv  # 前回の学習ペアを除外する場合
"""
import argparse
import csv
import json
import os
import sys
import random
import yaml
import pandas as pd
from collections import defaultdict
from tqdm import tqdm


# --- グローバル変数 ---
BIB_DATA = {}
RECORD_ID_TO_CLUSTER_ID = {}


# --- データ読み込み関数 ---

def load_bib_data_and_gt_clusters(yaml_path):
    """正解データのYAMLファイルから書誌情報とクラスタ情報をロードする"""
    global BIB_DATA, RECORD_ID_TO_CLUSTER_ID
    BIB_DATA = {}
    RECORD_ID_TO_CLUSTER_ID = {}
    
    if not os.path.exists(yaml_path):
        print(f"エラー: 書誌データファイルが見つかりません: {yaml_path}")
        sys.exit(1)
    
    try:
        with open(yaml_path, "r", encoding="utf-8") as f:
            all_data = yaml.safe_load(f)

        if isinstance(all_data, dict):
            possible_records_dict = all_data.get("records", all_data)

            if isinstance(possible_records_dict, dict):
                for value_list in possible_records_dict.values():
                    if isinstance(value_list, list):
                        for record in value_list:
                            if isinstance(record, dict) and "id" in record:
                                record_id = str(record["id"])
                                cluster_id = record.get("cluster_id")
                                actual_data = record.get("data", record)

                                actual_data_copy = dict(actual_data)
                                actual_data_copy.pop("id", None)
                                actual_data_copy.pop("cluster_id", None)

                                BIB_DATA[record_id] = actual_data_copy
                                if cluster_id is not None:
                                    RECORD_ID_TO_CLUSTER_ID[record_id] = cluster_id
        
        if not BIB_DATA:
            raise ValueError(f"{yaml_path} から書誌データがロードできませんでした。")
        
        print(f"{len(BIB_DATA)} 件の書誌データを {yaml_path} からロードしました。")
        print(f"{len(RECORD_ID_TO_CLUSTER_ID)} 件の Ground Truth クラスタマッピングをロードしました。")

    except Exception as e:
        print(f"エラー: 正解データファイル({yaml_path})の処理中にエラー: {e}")
        sys.exit(1)


def load_evaluation_results(csv_path, score_column):
    """評価結果CSVを読み込み、ペアとスコアの辞書を返す"""
    pair_scores = {}
    pair_ground_truth = {}
    
    if not os.path.exists(csv_path):
        print(f"エラー: 評価結果ファイルが見つかりません: {csv_path}")
        return pair_scores, pair_ground_truth

    try:
        with open(csv_path, "r", newline="", encoding="utf-8-sig") as infile:
            reader = csv.DictReader(infile)
            for row in reader:
                try:
                    id1 = row["record_id_1"]
                    id2 = row["record_id_2"]
                    score_str = row.get(score_column)
                    gt_str = row.get("ground_truth_similar", "")

                    if score_str is None or score_str.lower() == "none" or score_str == "":
                        score = 0.0
                    else:
                        score = float(score_str)

                    key = tuple(sorted((id1, id2)))
                    pair_scores[key] = score
                    
                    # Ground truthを解析
                    if gt_str.lower() == "true":
                        pair_ground_truth[key] = True
                    elif gt_str.lower() == "false":
                        pair_ground_truth[key] = False
                    else:
                        # YAMLから判定
                        c1 = RECORD_ID_TO_CLUSTER_ID.get(id1)
                        c2 = RECORD_ID_TO_CLUSTER_ID.get(id2)
                        pair_ground_truth[key] = c1 is not None and c1 == c2
                        
                except ValueError:
                    continue
                except KeyError:
                    continue
    except Exception as e:
        print(f"評価結果ファイル ({csv_path}) の読み込み中にエラー: {e}")

    print(f"{len(pair_scores)} 件のペア評価を {csv_path} からロードしました。")
    return pair_scores, pair_ground_truth


def load_labeled_pairs(csv_path):
    """過去にラベル付けされたペアをセットとして読み込む"""
    labeled_pairs = set()
    if not csv_path or not os.path.exists(csv_path):
        return labeled_pairs
    
    try:
        df = pd.read_csv(csv_path)
        for _, row in df.iterrows():
            pair = tuple(sorted((str(row['record_id_1']), str(row['record_id_2']))))
            labeled_pairs.add(pair)
        print(f"{len(labeled_pairs)} 件のラベル済みペアを {csv_path} からロードしました。")
    except Exception as e:
        print(f"警告: ラベル済みペアファイルの読み込みに失敗: {e}")
    
    return labeled_pairs


# --- 矛盾三角形検出関数 ---

def find_inconsistent_triangles(pair_scores, num_triangles_to_select):
    """非一貫性のある三角形を見つけ、矛盾度スコア順にソートして返す"""
    all_record_ids = set()
    for id1, id2 in pair_scores.keys():
        all_record_ids.add(id1)
        all_record_ids.add(id2)

    adj = defaultdict(set)
    for id1, id2 in pair_scores.keys():
        adj[id1].add(id2)
        adj[id2].add(id1)

    inconsistent_triangles_data = []
    sorted_nodes = sorted(list(all_record_ids))

    print("三角形の列挙と非一貫性スコアの計算を開始します...")
    for u_node in tqdm(sorted_nodes, desc="ノード処理中"):
        u_neighbors = list(adj[u_node])
        for i in range(len(u_neighbors)):
            for j in range(i + 1, len(u_neighbors)):
                v_node = u_neighbors[i]
                w_node = u_neighbors[j]

                if w_node in adj[v_node]:
                    key_uv = tuple(sorted((u_node, v_node)))
                    key_vw = tuple(sorted((v_node, w_node)))
                    key_wu = tuple(sorted((u_node, w_node)))

                    p_uv = pair_scores.get(key_uv, 0)
                    p_vw = pair_scores.get(key_vw, 0)
                    p_wu = pair_scores.get(key_wu, 0)

                    # 矛盾度スコア計算
                    inconsistency = (p_uv * p_vw * (1 - p_wu) + 
                                   p_vw * p_wu * (1 - p_uv) + 
                                   p_wu * p_uv * (1 - p_vw))

                    inconsistent_triangles_data.append({
                        "triangle": tuple(sorted((u_node, v_node, w_node))),
                        "inconsistency_score": inconsistency,
                        "edges": [
                            {"pair": (u_node, v_node), "score": p_uv},
                            {"pair": (v_node, w_node), "score": p_vw},
                            {"pair": (u_node, w_node), "score": p_wu},
                        ]
                    })

    unique_triangles = {d['triangle']: d for d in inconsistent_triangles_data}
    sorted_triangles = sorted(unique_triangles.values(), 
                             key=lambda x: x["inconsistency_score"], 
                             reverse=True)
    
    print(f"計算が完了したユニークな三角形の数: {len(sorted_triangles)}")
    
    return sorted_triangles[:num_triangles_to_select]


def extract_pairs_from_triangles(triangles, pair_ground_truth, labeled_pairs):
    """三角形から矛盾度の高い順にペアを抽出（重複排除）"""
    pairs_with_score = []
    seen_pairs = set()
    
    for triangle_data in triangles:
        for edge_data in triangle_data["edges"]:
            pair = tuple(sorted(edge_data["pair"]))
            if pair not in seen_pairs and pair not in labeled_pairs:
                is_similar = pair_ground_truth.get(pair, False)
                pairs_with_score.append({
                    "pair": pair,
                    "is_similar": is_similar,
                    "llm_score": edge_data["score"],
                    "inconsistency_score": triangle_data["inconsistency_score"]
                })
                seen_pairs.add(pair)
    
    # 矛盾度スコアでソート
    pairs_with_score.sort(key=lambda x: x["inconsistency_score"], reverse=True)
    return pairs_with_score


# --- プロンプト生成関数 ---

def get_record_details_for_finetuning_prompt(record_id, data_type):
    """レコードIDから書誌情報を取得してプロンプト用文字列を生成"""
    if not BIB_DATA:
        return "情報取得エラー: BIB_DATA未ロード"

    bib_details = BIB_DATA.get(str(record_id))
    if not bib_details:
        return f"レコードID {record_id} の書誌情報なし"

    if data_type == "music":
        title = bib_details.get("title", "Unknown")
        authors_str = bib_details.get("artist", "Unknown")
        publisher = bib_details.get("album", "Unknown")
        pubdate = bib_details.get("release_date", "Unknown")
        length = bib_details.get("length", "Unknown")
        return (f"Title: {title}\nArtist: {authors_str}\n"
                f"Album: {publisher}\nRelease Date: {pubdate}\nLength: {length}")
    elif data_type == "person":
        givenname = bib_details.get("givenname", "Unknown")
        surname = bib_details.get("surname", "Unknown")
        postcode = bib_details.get("postcode", "Unknown")
        suburb = bib_details.get("suburb", "Unknown")
        return (f"Given Name: {givenname}\nSurname: {surname}\n"
                f"Postcode: {postcode}\nSuburb: {suburb}")
    elif data_type == "walmart_amazon_product":
        name = bib_details.get("title", "Unknown")
        brand = bib_details.get("brand", "Unknown")
        modelno = bib_details.get("modelno", "Unknown")
        price = bib_details.get("price", "Unknown")
        return (f"Product Name: {name}\nBrand: {brand}\n"
                f"Model Number: {modelno}\nPrice: {price}")
    elif data_type == "wdc_product":
        name = bib_details.get("title", "Unknown")
        brand = bib_details.get("brand", "Unknown")
        description = bib_details.get("description", "Unknown")
        price = bib_details.get("price", "Unknown")
        return (f"Product Name: {name}\nBrand: {brand}\n"
                f"Description: {description}\nPrice: {price}")
    else:  # bib or default
        title = bib_details.get("bib1_title", "Unknown")
        authors_str = bib_details.get("bib1_author", "Unknown")
        publisher = bib_details.get("bib1_publisher", "Unknown")
        pubdate = bib_details.get("bib1_pubdate", "Unknown")
        return (f"Title: {title}\nAuthor: {authors_str}\n"
                f"Publisher: {publisher}\nPublication Date: {pubdate}")


def get_prompts(data_type):
    """データタイプに応じたシステムプロンプトを返す"""
    prompt_map = {
        "bib": (
            "You are an expert at determining whether two bibliographic records refer to essentially the same publication.\\n"
            "First, please clearly answer 'Yes' if you believe the two bibliographic records refer to the same publication, or 'No' otherwise.\\n"
            "Next, provide a confidence score from 0.0 (completely different) to 1.0 (completely identical) indicating your certainty in this judgment.\n"
            "Your judgment must strictly follow these rules:\n"
            " - If the confidence score is 0.5 or higher, your answer must be 'Yes'.\n"
            " - If the confidence score is below 0.5, your answer must be 'No'.\n"
        ),
        "music": (
            "You are an expert at determining whether two music records refer to essentially the same musical work.\\n"
            "First, please clearly answer 'Yes' if you believe the two music records refer to the same work, or 'No' otherwise.\\n"
            "Next, provide a confidence score from 0.0 (completely different) to 1.0 (completely identical) indicating your certainty in this judgment.\n"
            "Your judgment must strictly follow these rules:\n"
            " - If the confidence score is 0.5 or higher, your answer must be 'Yes'.\n"
            " - If the confidence score is below 0.5, your answer must be 'No'.\n"
        ),
        "person": (
            "You are an expert at determining whether two person records refer to essentially the same individual.\\n"
            "First, please clearly answer 'Yes' if you believe the two person records refer to the same individual, or 'No' otherwise.\\n"
            "Next, provide a confidence score from 0.0 (completely different) to 1.0 (completely identical) indicating your certainty in this judgment.\n"
            "Your judgment must strictly follow these rules:\n"
            " - If the confidence score is 0.5 or higher, your answer must be 'Yes'.\n"
            " - If the confidence score is below 0.5, your answer must be 'No'.\n"
        ),
        "walmart_amazon_product": (
            "You are an expert at determining whether two product records refer to essentially the same product.\\n"
            "First, please clearly answer 'Yes' if you believe the two product records refer to the same product, or 'No' otherwise.\\n"
            "Next, provide a confidence score from 0.0 (completely different) to 1.0 (completely identical) indicating your certainty in this judgment.\n"
            "Your judgment must strictly follow these rules:\n"
            " - If the confidence score is 0.5 or higher, your answer must be 'Yes'.\n"
            " - If the confidence score is below 0.5, your answer must be 'No'.\n"
        ),
        "wdc_product": (
            "You are an expert at determining whether two product records refer to essentially the same product.\\n"
            "First, please clearly answer 'Yes' if you believe the two product records refer to the same product, or 'No' otherwise.\\n"
            "Next, provide a confidence score from 0.0 (completely different) to 1.0 (completely identical) indicating your certainty in this judgment.\n"
            "Your judgment must strictly follow these rules:\n"
            " - If the confidence score is 0.5 or higher, your answer must be 'Yes'.\n"
            " - If the confidence score is below 0.5, your answer must be 'No'.\n"
        ),
    }
    return prompt_map.get(data_type, prompt_map["bib"])


def create_finetuning_message(record1_id, record2_id, is_truly_similar, data_type):
    """ファインチューニング用のメッセージを作成"""
    system_prompt = get_prompts(data_type)
    
    if data_type in ["walmart_amazon_product", "wdc_product"]:
        user_prompt = (
            f"Please determine whether the following two product records refer to essentially the same product.\\n\\n"
            f"Product 1:\\n{get_record_details_for_finetuning_prompt(record1_id, data_type)}\\n\\n"
            f"Product 2:\\n{get_record_details_for_finetuning_prompt(record2_id, data_type)}\\n\\n"
            "Do these refer to the same product?\\nAnswer:"
        )
    elif data_type == "music":
        user_prompt = (
            f"Please determine whether the following two music records refer to essentially the same musical work.\\n\\n"
            f"Record 1:\\n{get_record_details_for_finetuning_prompt(record1_id, data_type)}\\n\\n"
            f"Record 2:\\n{get_record_details_for_finetuning_prompt(record2_id, data_type)}\\n\\n"
            "Do these refer to the same work?\\nAnswer:"
        )
    elif data_type == "person":
        user_prompt = (
            f"Please determine whether the following two person records refer to essentially the same individual.\\n\\n"
            f"Record 1:\\n{get_record_details_for_finetuning_prompt(record1_id, data_type)}\\n\\n"
            f"Record 2:\\n{get_record_details_for_finetuning_prompt(record2_id, data_type)}\\n\\n"
            "Do these refer to the same person?\\nAnswer:"
        )
    else:  # bib
        user_prompt = (
            f"Please determine whether the following two bibliographic records refer to essentially the same publication.\\n\\n"
            f"Record 1:\\n{get_record_details_for_finetuning_prompt(record1_id, data_type)}\\n\\n"
            f"Record 2:\\n{get_record_details_for_finetuning_prompt(record2_id, data_type)}\\n\\n"
            "Do these refer to the same publication?\\nAnswer:"
        )
    
    if is_truly_similar:
        assistant_response = "Yes\\nConfidence Score: 1.0"
    else:
        assistant_response = "No\\nConfidence Score: 0.0"
    
    return {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
            {"role": "assistant", "content": assistant_response},
        ],
        "record_id_1": str(record1_id),
        "record_id_2": str(record2_id)
    }


# --- メイン処理 ---

def main():
    parser = argparse.ArgumentParser(
        description="評価結果CSVから矛盾三角形サンプリングでファインチューニングデータを作成"
    )
    parser.add_argument(
        "--evaluation_csv", required=True,
        help="評価結果CSVファイル（例: finetuned_XXX_details.csv）"
    )
    parser.add_argument(
        "--ground_truth_yaml", required=True,
        help="正解データのYAMLファイル（例: record.yml）"
    )
    parser.add_argument(
        "--output_jsonl", required=True,
        help="出力するJSONLファイルのパス"
    )
    parser.add_argument(
        "--output_pairs_csv", default=None,
        help="[任意] 選択されたペアのCSVファイル（次回の学習で除外するため）"
    )
    parser.add_argument(
        "--data_type", required=True,
        choices=["bib", "music", "person", "walmart_amazon_product", "wdc_product"],
        help="データの種類"
    )
    parser.add_argument(
        "--score_column", default="score",
        help="スコア列名（デフォルト: score）"
    )
    parser.add_argument(
        "--num_samples", type=int, default=100,
        help="生成するサンプル数（デフォルト: 100）"
    )
    parser.add_argument(
        "--num_triangles", type=int, default=5000,
        help="検出する三角形の最大数（デフォルト: 5000）"
    )
    parser.add_argument(
        "--labeled_pairs_csv", default=None,
        help="過去にラベル付けされたペアのCSV（これらは除外される）"
    )
    parser.add_argument(
        "--balance_ratio", type=float, default=0.5,
        help="正例の比率（0.0-1.0、デフォルト: 0.5で50:50）"
    )

    args = parser.parse_args()

    print("=" * 60)
    print("評価結果から矛盾三角形サンプリングでファインチューニングデータを作成")
    print("=" * 60)

    # 1. 正解データをロード
    load_bib_data_and_gt_clusters(args.ground_truth_yaml)

    # 2. 過去のラベル済みペアをロード
    labeled_pairs = load_labeled_pairs(args.labeled_pairs_csv)

    # 3. 評価結果をロード
    pair_scores, pair_ground_truth = load_evaluation_results(
        args.evaluation_csv, args.score_column
    )
    
    if not pair_scores:
        print("評価スコアがロードできなかったため、処理を終了します。")
        return

    # 4. 矛盾三角形を検出
    triangles = find_inconsistent_triangles(pair_scores, args.num_triangles)
    print(f"上位 {len(triangles)} 件の矛盾三角形を検出しました")

    # 5. 三角形からペアを抽出
    candidate_pairs = extract_pairs_from_triangles(
        triangles, pair_ground_truth, labeled_pairs
    )
    print(f"候補ペア数: {len(candidate_pairs)}")

    # 6. ファインチューニングデータを作成
    finetuning_samples = []
    selected_pairs_info = []
    
    for pair_data in candidate_pairs:
        if len(finetuning_samples) >= args.num_samples:
            break
        
        pair = pair_data["pair"]
        message = create_finetuning_message(
            pair[0], pair[1], pair_data["is_similar"], args.data_type
        )
        finetuning_samples.append(message)
        selected_pairs_info.append({
            "record_id_1": pair[0],
            "record_id_2": pair[1],
            "is_similar": pair_data["is_similar"],
            "llm_score": pair_data["llm_score"],
            "inconsistency_score": pair_data["inconsistency_score"]
        })

    # 7. バランス確認
    positive_count = sum(1 for s in finetuning_samples 
                        if 'Yes' in s['messages'][2]['content'])
    negative_count = len(finetuning_samples) - positive_count
    
    print(f"\n初期サンプリング結果: 正例={positive_count}, 負例={negative_count}")

    # 8. バランス調整（必要な場合）
    target_positive = int(args.num_samples * args.balance_ratio)
    target_negative = args.num_samples - target_positive
    
    if positive_count < target_positive or negative_count < target_negative:
        print(f"バランス調整中... 目標: 正例={target_positive}, 負例={target_negative}")
        
        # 不足分を評価結果CSVから追加
        try:
            df = pd.read_csv(args.evaluation_csv)
            existing_pairs = set(tuple(sorted((s['record_id_1'], s['record_id_2']))) 
                               for s in finetuning_samples)
            existing_pairs = existing_pairs.union(labeled_pairs)
            
            df['pair_tuple'] = df.apply(
                lambda row: tuple(sorted((str(row['record_id_1']), str(row['record_id_2'])))), 
                axis=1
            )
            candidate_df = df[~df['pair_tuple'].isin(existing_pairs)]
            
            # 正例を追加
            needed_positive = target_positive - positive_count
            if needed_positive > 0:
                pos_candidates = candidate_df[candidate_df['ground_truth_similar'] == True]
                for _, row in pos_candidates.head(needed_positive).iterrows():
                    message = create_finetuning_message(
                        row['record_id_1'], row['record_id_2'], True, args.data_type
                    )
                    finetuning_samples.append(message)
                    selected_pairs_info.append({
                        "record_id_1": str(row['record_id_1']),
                        "record_id_2": str(row['record_id_2']),
                        "is_similar": True,
                        "llm_score": row[args.score_column],
                        "inconsistency_score": 0
                    })
            
            # 負例を追加
            needed_negative = target_negative - negative_count
            if needed_negative > 0:
                neg_candidates = candidate_df[candidate_df['ground_truth_similar'] == False]
                for _, row in neg_candidates.head(needed_negative).iterrows():
                    message = create_finetuning_message(
                        row['record_id_1'], row['record_id_2'], False, args.data_type
                    )
                    finetuning_samples.append(message)
                    selected_pairs_info.append({
                        "record_id_1": str(row['record_id_1']),
                        "record_id_2": str(row['record_id_2']),
                        "is_similar": False,
                        "llm_score": row[args.score_column],
                        "inconsistency_score": 0
                    })
        except Exception as e:
            print(f"警告: バランス調整中にエラー: {e}")

    # 9. 最終的に指定件数に切り詰め（超過している場合）
    if len(finetuning_samples) > args.num_samples:
        # 正例と負例をバランスよく削減
        positive_samples = [s for s in finetuning_samples if 'Yes' in s['messages'][2]['content']]
        negative_samples = [s for s in finetuning_samples if 'No' in s['messages'][2]['content']]
        
        target_each = args.num_samples // 2
        
        # 両方が目標以上ある場合はそれぞれから削減
        if len(positive_samples) >= target_each and len(negative_samples) >= target_each:
            import random
            positive_samples = random.sample(positive_samples, target_each)
            negative_samples = random.sample(negative_samples, args.num_samples - target_each)
            finetuning_samples = positive_samples + negative_samples
        else:
            # 片方が少ない場合は全体からランダムに削減
            import random
            finetuning_samples = random.sample(finetuning_samples, args.num_samples)
    
    # 最終バランス確認
    final_positive = sum(1 for s in finetuning_samples 
                        if 'Yes' in s['messages'][2]['content'])
    final_negative = len(finetuning_samples) - final_positive
    
    print("-" * 40)
    print(f"最終サンプル数: {len(finetuning_samples)}")
    print(f"最終バランス: 正例={final_positive}, 負例={final_negative}")
    print("-" * 40)

    # 10. JSONLファイルに保存
    os.makedirs(os.path.dirname(args.output_jsonl) or '.', exist_ok=True)
    with open(args.output_jsonl, 'w', encoding='utf-8') as f:
        for entry in finetuning_samples:
            openai_entry = {"messages": entry["messages"]}
            f.write(json.dumps(openai_entry, ensure_ascii=False) + '\n')
    print(f"ファインチューニングデータを {args.output_jsonl} に保存しました。")

    # 11. 選択されたペアのCSVを保存（次回の除外用）
    if args.output_pairs_csv:
        os.makedirs(os.path.dirname(args.output_pairs_csv) or '.', exist_ok=True)
        with open(args.output_pairs_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                "record_id_1", "record_id_2", "is_similar", 
                "llm_score", "inconsistency_score"
            ])
            writer.writeheader()
            writer.writerows(selected_pairs_info)
        print(f"選択されたペア情報を {args.output_pairs_csv} に保存しました。")

    print("\n処理が完了しました。")


if __name__ == "__main__":
    main()

