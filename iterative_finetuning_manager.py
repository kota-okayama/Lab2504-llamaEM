"""
繰り返しファインチューニング用データ管理スクリプト

このスクリプトは、複数イテレーションのファインチューニングデータを管理します。
累積学習戦略（ベースモデル + 累積データ）を推奨・サポートします。

使用例:
    # イテレーション1のデータを作成（100件）
    python3 iterative_finetuning_manager.py \
        --iteration 1 \
        --evaluation_csv /path/to/base_model_evaluation.csv \
        --ground_truth_yaml /path/to/record.yml \
        --output_dir /path/to/finetuning_data \
        --data_type bib \
        --samples_per_iteration 100
    
    # イテレーション2のデータを作成（前回のペアを除外して追加100件）
    python3 iterative_finetuning_manager.py \
        --iteration 2 \
        --evaluation_csv /path/to/iter1_model_evaluation.csv \
        --ground_truth_yaml /path/to/record.yml \
        --output_dir /path/to/finetuning_data \
        --data_type bib \
        --samples_per_iteration 100
    
    # 累積データの統合（200件のデータを生成）
    python3 iterative_finetuning_manager.py \
        --merge_iterations \
        --output_dir /path/to/finetuning_data \
        --max_iteration 2
"""
import argparse
import json
import os
import glob


def get_iteration_paths(output_dir, iteration):
    """イテレーション用のファイルパスを生成"""
    return {
        "jsonl": os.path.join(output_dir, f"iteration_{iteration}", f"finetuning_data_iter{iteration}.jsonl"),
        "pairs_csv": os.path.join(output_dir, f"iteration_{iteration}", f"selected_pairs_iter{iteration}.csv"),
        "cumulative_jsonl": os.path.join(output_dir, f"cumulative_data_up_to_iter{iteration}.jsonl"),
        "cumulative_pairs": os.path.join(output_dir, f"cumulative_pairs_up_to_iter{iteration}.csv"),
    }


def get_all_previous_pairs_csv(output_dir, current_iteration):
    """過去のすべてのイテレーションのペアCSVパスをリストで返す"""
    pairs_files = []
    for i in range(1, current_iteration):
        paths = get_iteration_paths(output_dir, i)
        if os.path.exists(paths["pairs_csv"]):
            pairs_files.append(paths["pairs_csv"])
    return pairs_files


def merge_pairs_csvs(pairs_files, output_path):
    """複数のペアCSVファイルを1つに統合"""
    import pandas as pd
    
    all_dfs = []
    for f in pairs_files:
        if os.path.exists(f):
            df = pd.read_csv(f)
            all_dfs.append(df)
    
    if all_dfs:
        merged_df = pd.concat(all_dfs, ignore_index=True)
        # 重複排除
        merged_df = merged_df.drop_duplicates(subset=['record_id_1', 'record_id_2'])
        merged_df.to_csv(output_path, index=False)
        print(f"累積ペア情報を {output_path} に保存しました（{len(merged_df)}件）")
        return output_path
    return None


def merge_jsonl_files(jsonl_files, output_path):
    """複数のJSONLファイルを1つに統合"""
    all_samples = []
    seen_pairs = set()
    
    for jsonl_path in jsonl_files:
        if os.path.exists(jsonl_path):
            with open(jsonl_path, 'r', encoding='utf-8') as f:
                for line in f:
                    sample = json.loads(line)
                    # ペアを抽出してdedup
                    user_content = sample.get("messages", [{}])[1].get("content", "")
                    # シンプルなハッシュでdedup
                    content_hash = hash(user_content)
                    if content_hash not in seen_pairs:
                        all_samples.append(sample)
                        seen_pairs.add(content_hash)
    
    os.makedirs(os.path.dirname(output_path) or '.', exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        for sample in all_samples:
            f.write(json.dumps(sample, ensure_ascii=False) + '\n')
    
    print(f"累積学習データを {output_path} に保存しました（{len(all_samples)}件）")
    return output_path


def create_iteration_data(args):
    """指定されたイテレーションのファインチューニングデータを作成"""
    import subprocess
    
    paths = get_iteration_paths(args.output_dir, args.iteration)
    os.makedirs(os.path.dirname(paths["jsonl"]), exist_ok=True)
    
    # 過去のペアを統合して除外リストを作成
    previous_pairs_files = get_all_previous_pairs_csv(args.output_dir, args.iteration)
    labeled_pairs_arg = None
    
    if previous_pairs_files:
        cumulative_pairs_path = os.path.join(
            args.output_dir, 
            f"_temp_cumulative_pairs_for_iter{args.iteration}.csv"
        )
        merge_pairs_csvs(previous_pairs_files, cumulative_pairs_path)
        labeled_pairs_arg = cumulative_pairs_path
        print(f"過去 {len(previous_pairs_files)} イテレーションのペアを除外リストとして使用")
    
    # create_finetuning_from_evaluation_results.py を呼び出す
    cmd = [
        "python3",
        os.path.join(os.path.dirname(__file__), "create_finetuning_from_evaluation_results.py"),
        "--evaluation_csv", args.evaluation_csv,
        "--ground_truth_yaml", args.ground_truth_yaml,
        "--output_jsonl", paths["jsonl"],
        "--output_pairs_csv", paths["pairs_csv"],
        "--data_type", args.data_type,
        "--num_samples", str(args.samples_per_iteration),
        "--score_column", args.score_column,
    ]
    
    if labeled_pairs_arg:
        cmd.extend(["--labeled_pairs_csv", labeled_pairs_arg])
    
    print(f"\n実行コマンド: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=False)
    
    if result.returncode != 0:
        print(f"エラー: イテレーション {args.iteration} のデータ作成に失敗しました")
        return
    
    # 一時ファイルを削除
    if labeled_pairs_arg and os.path.exists(labeled_pairs_arg):
        os.remove(labeled_pairs_arg)
    
    # 累積データを作成
    all_jsonl_files = []
    all_pairs_files = []
    for i in range(1, args.iteration + 1):
        iter_paths = get_iteration_paths(args.output_dir, i)
        if os.path.exists(iter_paths["jsonl"]):
            all_jsonl_files.append(iter_paths["jsonl"])
        if os.path.exists(iter_paths["pairs_csv"]):
            all_pairs_files.append(iter_paths["pairs_csv"])
    
    # 累積JSONLを作成
    merge_jsonl_files(all_jsonl_files, paths["cumulative_jsonl"])
    merge_pairs_csvs(all_pairs_files, paths["cumulative_pairs"])
    
    print(f"\n✅ イテレーション {args.iteration} 完了")
    print(f"   - このイテレーションのデータ: {paths['jsonl']}")
    print(f"   - 累積データ（ベースモデル学習用）: {paths['cumulative_jsonl']}")


def merge_all_iterations(args):
    """すべてのイテレーションのデータを統合"""
    all_jsonl_files = []
    all_pairs_files = []
    
    for i in range(1, args.max_iteration + 1):
        paths = get_iteration_paths(args.output_dir, i)
        if os.path.exists(paths["jsonl"]):
            all_jsonl_files.append(paths["jsonl"])
            print(f"  - イテレーション {i}: {paths['jsonl']}")
        if os.path.exists(paths["pairs_csv"]):
            all_pairs_files.append(paths["pairs_csv"])
    
    if not all_jsonl_files:
        print("エラー: 統合するデータが見つかりません")
        return
    
    output_jsonl = os.path.join(args.output_dir, f"merged_iterations_1_to_{args.max_iteration}.jsonl")
    output_pairs = os.path.join(args.output_dir, f"merged_pairs_1_to_{args.max_iteration}.csv")
    
    merge_jsonl_files(all_jsonl_files, output_jsonl)
    merge_pairs_csvs(all_pairs_files, output_pairs)
    
    print(f"\n✅ イテレーション 1 〜 {args.max_iteration} の統合完了")
    print(f"   - 統合データ: {output_jsonl}")


def main():
    parser = argparse.ArgumentParser(
        description="繰り返しファインチューニング用データ管理ツール",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用例:
  # イテレーション1のデータ作成
  python3 iterative_finetuning_manager.py \\
      --iteration 1 \\
      --evaluation_csv base_eval.csv \\
      --ground_truth_yaml record.yml \\
      --output_dir ./finetuning_data \\
      --data_type bib \\
      --samples_per_iteration 100
  
  # イテレーション2のデータ作成（100件ファインチューニング後の評価結果から）
  python3 iterative_finetuning_manager.py \\
      --iteration 2 \\
      --evaluation_csv iter1_eval.csv \\
      --ground_truth_yaml record.yml \\
      --output_dir ./finetuning_data \\
      --data_type bib \\
      --samples_per_iteration 100
  
  # 全イテレーションのデータを統合
  python3 iterative_finetuning_manager.py \\
      --merge_iterations \\
      --output_dir ./finetuning_data \\
      --max_iteration 3

推奨ワークフロー（累積学習戦略）:
  1. ベースモデルで評価 → イテレーション1のデータ作成（100件）
  2. ベースモデル + 100件でファインチューニング
  3. イテレーション1モデルで評価 → イテレーション2のデータ作成（追加100件）
  4. ベースモデル + 200件（累積データ）でファインチューニング
  5. 繰り返し...
"""
    )
    
    parser.add_argument("--iteration", type=int, help="作成するイテレーション番号")
    parser.add_argument("--evaluation_csv", help="評価結果CSVファイル")
    parser.add_argument("--ground_truth_yaml", help="正解データYAML")
    parser.add_argument("--output_dir", required=True, help="出力ディレクトリ")
    parser.add_argument("--data_type", default="bib", 
                       choices=["bib", "music", "person", "walmart_amazon_product", "wdc_product"])
    parser.add_argument("--samples_per_iteration", type=int, default=100)
    parser.add_argument("--score_column", default="score")
    parser.add_argument("--merge_iterations", action="store_true", 
                       help="すべてのイテレーションを統合")
    parser.add_argument("--max_iteration", type=int, 
                       help="統合する最大イテレーション番号")

    args = parser.parse_args()

    if args.merge_iterations:
        if not args.max_iteration:
            parser.error("--merge_iterations には --max_iteration が必要です")
        merge_all_iterations(args)
    elif args.iteration:
        if not args.evaluation_csv or not args.ground_truth_yaml:
            parser.error("--iteration には --evaluation_csv と --ground_truth_yaml が必要です")
        create_iteration_data(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()











