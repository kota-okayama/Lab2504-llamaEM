"""
JSONLファインチューニングデータからペア情報をCSVに抽出するスクリプト

使用例:
    python3 extract_pairs_from_jsonl.py \
        --input_jsonl finetuning_data.jsonl \
        --output_csv extracted_pairs.csv
"""
import argparse
import json
import csv
import re


def extract_record_ids_from_message(messages):
    """メッセージからレコードIDを抽出（ヒューリスティック）"""
    user_content = messages[1]["content"] if len(messages) > 1 else ""
    
    # UUID形式を探す
    uuid_pattern = r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'
    uuids = re.findall(uuid_pattern, user_content, re.IGNORECASE)
    
    if len(uuids) >= 2:
        return uuids[0], uuids[1]
    
    # Record 1/Record 2 パターンで抽出を試みる
    # この方法は確実ではないので、見つからない場合はNoneを返す
    return None, None


def main():
    parser = argparse.ArgumentParser(description="JSONLからペア情報を抽出")
    parser.add_argument("--input_jsonl", required=True, help="入力JSONLファイル")
    parser.add_argument("--output_csv", required=True, help="出力CSVファイル")
    
    args = parser.parse_args()
    
    pairs = []
    with open(args.input_jsonl, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            try:
                data = json.loads(line)
                messages = data.get("messages", [])
                
                # アシスタントの回答からis_similarを判定
                assistant_content = messages[2]["content"] if len(messages) > 2 else ""
                is_similar = "Yes" in assistant_content
                
                # レコードIDを抽出（可能な場合）
                id1, id2 = extract_record_ids_from_message(messages)
                
                if id1 and id2:
                    pairs.append({
                        "record_id_1": id1,
                        "record_id_2": id2,
                        "is_similar": is_similar
                    })
                else:
                    print(f"警告: 行 {line_num} からレコードIDを抽出できませんでした")
                    
            except json.JSONDecodeError:
                print(f"警告: 行 {line_num} のJSON解析に失敗")
    
    # CSVに保存
    with open(args.output_csv, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=["record_id_1", "record_id_2", "is_similar"])
        writer.writeheader()
        writer.writerows(pairs)
    
    print(f"{len(pairs)} 件のペアを {args.output_csv} に保存しました")


if __name__ == "__main__":
    main()











