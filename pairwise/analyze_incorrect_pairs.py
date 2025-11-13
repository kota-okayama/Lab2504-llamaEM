#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
間違ったペアの分析スクリプト
LLMの出力（reasoning）を含めて表示
"""

import pandas as pd
import sys
import argparse
from pathlib import Path


def analyze_incorrect_pairs(csv_file, output_file=None):
    """
    間違ったペアを抽出して分析する
    
    Args:
        csv_file: 詳細結果CSVファイルのパス
        output_file: 出力ファイル名（Noneの場合は標準出力）
    """
    # CSVファイルの読み込み
    df = pd.read_csv(csv_file)
    
    print(f"📊 評価結果の読み込み: {csv_file}")
    print(f"  総ペア数: {len(df)}")
    
    # 間違ったペアを抽出
    incorrect_df = df[df['ground_truth_similar'] != df['predicted_similar']]
    
    print(f"  間違ったペア数: {len(incorrect_df)}")
    
    if len(incorrect_df) == 0:
        print("✅ 全てのペアが正しく予測されました！")
        return
    
    # エラータイプ別に集計
    false_positives = incorrect_df[
        (incorrect_df['ground_truth_similar'] == False) & 
        (incorrect_df['predicted_similar'] == True)
    ]
    false_negatives = incorrect_df[
        (incorrect_df['ground_truth_similar'] == True) & 
        (incorrect_df['predicted_similar'] == False)
    ]
    
    print(f"\n📈 エラー内訳:")
    print(f"  False Positives (FP): {len(false_positives)}件")
    print(f"    → 実際は不一致だが、LLMが一致と予測")
    print(f"  False Negatives (FN): {len(false_negatives)}件")
    print(f"    → 実際は一致だが、LLMが不一致と予測")
    
    # 出力先の決定
    if output_file:
        output_path = Path(output_file)
        f = open(output_path, 'w', encoding='utf-8')
        print(f"\n📝 結果を {output_file} に保存します...")
    else:
        f = sys.stdout
    
    # ヘッダー
    f.write("=" * 100 + "\n")
    f.write("間違ったペアの詳細分析レポート\n")
    f.write("=" * 100 + "\n\n")
    
    f.write(f"総ペア数: {len(df)}\n")
    f.write(f"間違ったペア数: {len(incorrect_df)}\n")
    f.write(f"正解率: {(len(df) - len(incorrect_df)) / len(df) * 100:.2f}%\n\n")
    
    # False Positives (FP)
    if len(false_positives) > 0:
        f.write("=" * 100 + "\n")
        f.write(f"False Positives (FP): {len(false_positives)}件\n")
        f.write("実際は不一致だが、LLMが一致と予測\n")
        f.write("=" * 100 + "\n\n")
        
        for idx, row in false_positives.iterrows():
            f.write(f"-" * 100 + "\n")
            f.write(f"ペア番号: {idx + 1}\n")
            f.write(f"Record ID 1: {row['record_id_1']}\n")
            f.write(f"Record ID 2: {row['record_id_2']}\n")
            f.write(f"正解: 不一致 (False)\n")
            f.write(f"予測: 一致 (True)\n")
            f.write(f"スコア: {row['score']}\n")
            f.write(f"\nLLMの出力:\n")
            f.write(f"{'-' * 80}\n")
            if pd.notna(row.get('llm_response')):
                f.write(f"{row['llm_response']}\n")
            else:
                f.write("（LLM出力が記録されていません）\n")
            f.write(f"{'-' * 80}\n\n")
    
    # False Negatives (FN)
    if len(false_negatives) > 0:
        f.write("=" * 100 + "\n")
        f.write(f"False Negatives (FN): {len(false_negatives)}件\n")
        f.write("実際は一致だが、LLMが不一致と予測\n")
        f.write("=" * 100 + "\n\n")
        
        for idx, row in false_negatives.iterrows():
            f.write(f"-" * 100 + "\n")
            f.write(f"ペア番号: {idx + 1}\n")
            f.write(f"Record ID 1: {row['record_id_1']}\n")
            f.write(f"Record ID 2: {row['record_id_2']}\n")
            f.write(f"正解: 一致 (True)\n")
            f.write(f"予測: 不一致 (False)\n")
            f.write(f"スコア: {row['score']}\n")
            f.write(f"\nLLMの出力:\n")
            f.write(f"{'-' * 80}\n")
            if pd.notna(row.get('llm_response')):
                f.write(f"{row['llm_response']}\n")
            else:
                f.write("（LLM出力が記録されていません）\n")
            f.write(f"{'-' * 80}\n\n")
    
    # スコア分布の分析
    f.write("=" * 100 + "\n")
    f.write("スコア分布の分析\n")
    f.write("=" * 100 + "\n\n")
    
    f.write(f"間違ったペアの平均スコア: {incorrect_df['score'].mean():.3f}\n")
    f.write(f"間違ったペアのスコア範囲: {incorrect_df['score'].min():.3f} ~ {incorrect_df['score'].max():.3f}\n\n")
    
    f.write(f"FPの平均スコア: {false_positives['score'].mean():.3f}\n")
    f.write(f"FNの平均スコア: {false_negatives['score'].mean():.3f}\n\n")
    
    # 閾値の提案
    f.write("=" * 100 + "\n")
    f.write("閾値の最適化提案\n")
    f.write("=" * 100 + "\n\n")
    
    thresholds = [0.3, 0.4, 0.5, 0.6, 0.7]
    f.write("異なる閾値での予測結果:\n\n")
    
    for threshold in thresholds:
        predicted_with_threshold = df['score'] >= threshold
        correct = (predicted_with_threshold == df['ground_truth_similar']).sum()
        accuracy = correct / len(df) * 100
        
        fp_count = ((df['ground_truth_similar'] == False) & (predicted_with_threshold == True)).sum()
        fn_count = ((df['ground_truth_similar'] == True) & (predicted_with_threshold == False)).sum()
        
        f.write(f"閾値 {threshold}: 正解率 {accuracy:.2f}% (FP: {fp_count}, FN: {fn_count})\n")
    
    f.write("\n")
    
    if output_file:
        f.close()
        print(f"✅ 完了: {output_file}")
    
    return incorrect_df


def main():
    parser = argparse.ArgumentParser(
        description="間違ったペアの詳細分析"
    )
    parser.add_argument(
        "csv_file",
        help="詳細結果CSVファイルのパス（*_details.csv）"
    )
    parser.add_argument(
        "-o", "--output",
        help="出力ファイル名（指定しない場合は標準出力）",
        default=None
    )
    
    args = parser.parse_args()
    
    if not Path(args.csv_file).exists():
        print(f"❌ エラー: ファイルが見つかりません: {args.csv_file}")
        sys.exit(1)
    
    analyze_incorrect_pairs(args.csv_file, args.output)


if __name__ == "__main__":
    main()





































