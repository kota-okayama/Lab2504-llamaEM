#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Llama評価のデバッグ用スクリプト

結果ファイルが生成されない原因を特定するため、詳細なデバッグ情報を出力します。
"""

import os
import sys
import argparse
import yaml
import pandas as pd
import json
import pickle
from pathlib import Path
import traceback
from datetime import datetime

def debug_print(message, level="INFO"):
    """デバッグメッセージを出力"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] [{level}] {message}")

def check_file_permissions(file_path):
    """ファイルの権限を確認"""
    try:
        path = Path(file_path)
        parent_dir = path.parent
        
        debug_print(f"ファイルパス: {file_path}")
        debug_print(f"親ディレクトリ: {parent_dir}")
        debug_print(f"親ディレクトリ存在: {parent_dir.exists()}")
        debug_print(f"親ディレクトリ書き込み可能: {os.access(parent_dir, os.W_OK)}")
        
        if path.exists():
            debug_print(f"ファイル既存: {path.exists()}")
            debug_print(f"ファイルサイズ: {path.stat().st_size} bytes")
            debug_print(f"ファイル書き込み可能: {os.access(path, os.W_OK)}")
        
        return True
    except Exception as e:
        debug_print(f"権限チェックエラー: {e}", "ERROR")
        return False

def test_file_creation(output_dir):
    """テストファイルの作成を試行"""
    try:
        test_file = os.path.join(output_dir, "test_write.txt")
        debug_print(f"テストファイル作成試行: {test_file}")
        
        with open(test_file, 'w') as f:
            f.write("test")
        
        debug_print("✓ テストファイル作成成功")
        
        # テストファイル削除
        os.remove(test_file)
        debug_print("✓ テストファイル削除成功")
        return True
        
    except Exception as e:
        debug_print(f"✗ テストファイル作成失敗: {e}", "ERROR")
        return False

def debug_yaml_loading(yaml_path):
    """YAMLファイルの読み込みをデバッグ"""
    debug_print("=== YAML読み込みデバッグ ===")
    
    try:
        debug_print(f"YAMLファイルパス: {yaml_path}")
        debug_print(f"ファイル存在: {os.path.exists(yaml_path)}")
        
        if not os.path.exists(yaml_path):
            debug_print("YAMLファイルが見つかりません", "ERROR")
            return False
        
        file_size = os.path.getsize(yaml_path)
        debug_print(f"ファイルサイズ: {file_size} bytes")
        
        with open(yaml_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        
        debug_print(f"YAML読み込み成功")
        debug_print(f"トップレベルキー: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
        
        if 'records' in data:
            debug_print(f"レコード数: {len(data['records'])}")
            debug_print(f"最初の5クラスタID: {list(data['records'].keys())[:5]}")
        
        return True
        
    except Exception as e:
        debug_print(f"YAML読み込みエラー: {e}", "ERROR")
        debug_print(f"トレースバック: {traceback.format_exc()}", "ERROR")
        return False

def debug_csv_loading(csv_path, limit=None):
    """CSVファイルの読み込みをデバッグ"""
    debug_print("=== CSV読み込みデバッグ ===")
    
    try:
        debug_print(f"CSVファイルパス: {csv_path}")
        debug_print(f"ファイル存在: {os.path.exists(csv_path)}")
        
        if not os.path.exists(csv_path):
            debug_print("CSVファイルが見つかりません", "ERROR")
            return False
        
        file_size = os.path.getsize(csv_path)
        debug_print(f"ファイルサイズ: {file_size} bytes")
        
        # ヘッダー確認
        with open(csv_path, 'r') as f:
            first_line = f.readline().strip()
            debug_print(f"CSVヘッダー: {first_line}")
        
        pairs_df = pd.read_csv(csv_path)
        debug_print(f"総ペア数: {len(pairs_df)}")
        
        if limit:
            pairs_df = pairs_df.head(limit)
            debug_print(f"制限後ペア数: {len(pairs_df)}")
        
        debug_print(f"カラム名: {list(pairs_df.columns)}")
        debug_print(f"最初の3行:")
        for i, row in pairs_df.head(3).iterrows():
            debug_print(f"  {i}: {row['record_id_1']} -> {row['record_id_2']}")
        
        return True
        
    except Exception as e:
        debug_print(f"CSV読み込みエラー: {e}", "ERROR")
        debug_print(f"トレースバック: {traceback.format_exc()}", "ERROR")
        return False

def debug_output_directory(output_dir):
    """出力ディレクトリをデバッグ"""
    debug_print("=== 出力ディレクトリデバッグ ===")
    
    try:
        debug_print(f"出力ディレクトリ: {output_dir}")
        debug_print(f"絶対パス: {os.path.abspath(output_dir)}")
        
        # ディレクトリ作成試行
        os.makedirs(output_dir, exist_ok=True)
        debug_print("✓ ディレクトリ作成成功")
        
        # 権限確認
        debug_print(f"ディレクトリ存在: {os.path.exists(output_dir)}")
        debug_print(f"書き込み権限: {os.access(output_dir, os.W_OK)}")
        debug_print(f"実行権限: {os.access(output_dir, os.X_OK)}")
        
        # テストファイル作成
        return test_file_creation(output_dir)
        
    except Exception as e:
        debug_print(f"出力ディレクトリエラー: {e}", "ERROR")
        debug_print(f"トレースバック: {traceback.format_exc()}", "ERROR")
        return False

def debug_file_generation(args):
    """ファイル生成プロセスをデバッグ"""
    debug_print("=== ファイル生成デバッグ ===")
    
    try:
        # 出力ディレクトリ
        output_dir = "/Users/kasiwamochi/Document/Lab2501/results_wdc/run_1k_wdc/evaluation_results"
        if not debug_output_directory(output_dir):
            return False
        
        # ファイル名生成
        import time
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        base_filename = f"debug_test_{timestamp}"
        
        # 詳細結果CSV
        detailed_csv_filename = os.path.join(output_dir, f"{base_filename}_details.csv")
        debug_print(f"詳細CSVファイル名: {detailed_csv_filename}")
        
        # レポートTXT
        report_filename = os.path.join(output_dir, f"{base_filename}_report.txt")
        debug_print(f"レポートファイル名: {report_filename}")
        
        # テストデータ作成
        test_data = [{
            "record_id_1": "test1",
            "record_id_2": "test2", 
            "ground_truth_similar": False,
            "predicted_similar": False,
            "score": 0.1,
            "error": None
        }]
        
        # CSV作成テスト
        debug_print("CSV作成テスト開始...")
        test_df = pd.DataFrame(test_data)
        test_df.to_csv(detailed_csv_filename, index=False, encoding="utf-8-sig")
        debug_print("✓ CSV作成成功")
        
        # ファイル確認
        if os.path.exists(detailed_csv_filename):
            size = os.path.getsize(detailed_csv_filename)
            debug_print(f"✓ CSVファイル確認: {size} bytes")
        else:
            debug_print("✗ CSVファイルが見つかりません", "ERROR")
            return False
        
        # レポート作成テスト
        debug_print("レポート作成テスト開始...")
        report_content = f"""# デバッグテストレポート
日付: {time.strftime("%Y-%m-%d %H:%M:%S")}

## テスト結果
- ファイル生成: 成功
- 出力ディレクトリ: {output_dir}
- 詳細CSV: {detailed_csv_filename}
- レポート: {report_filename}
"""
        
        with open(report_filename, "w", encoding="utf-8") as f:
            f.write(report_content)
        debug_print("✓ レポート作成成功")
        
        # ファイル確認
        if os.path.exists(report_filename):
            size = os.path.getsize(report_filename)
            debug_print(f"✓ レポートファイル確認: {size} bytes")
        else:
            debug_print("✗ レポートファイルが見つかりません", "ERROR")
            return False
        
        debug_print("✓ ファイル生成テスト完了")
        return True
        
    except Exception as e:
        debug_print(f"ファイル生成エラー: {e}", "ERROR")
        debug_print(f"トレースバック: {traceback.format_exc()}", "ERROR")
        return False

def debug_environment():
    """実行環境をデバッグ"""
    debug_print("=== 実行環境デバッグ ===")
    
    try:
        debug_print(f"Python バージョン: {sys.version}")
        debug_print(f"現在の作業ディレクトリ: {os.getcwd()}")
        debug_print(f"スクリプトの場所: {os.path.abspath(__file__)}")
        debug_print(f"ユーザー: {os.getenv('USER', 'unknown')}")
        debug_print(f"ホームディレクトリ: {os.path.expanduser('~')}")
        
        # 必要なライブラリの確認
        required_modules = ['pandas', 'yaml', 'pickle', 'asyncio', 'aiohttp']
        for module in required_modules:
            try:
                __import__(module)
                debug_print(f"✓ {module}: 利用可能")
            except ImportError as e:
                debug_print(f"✗ {module}: {e}", "ERROR")
        
        return True
        
    except Exception as e:
        debug_print(f"環境デバッグエラー: {e}", "ERROR")
        return False

def main():
    parser = argparse.ArgumentParser(description="Llama評価デバッグスクリプト")
    parser.add_argument("--pairs_csv", required=True, help="評価ペアのCSVファイルパス")
    parser.add_argument("--ground_truth_yaml", required=True, help="正解データのYAMLファイルパス")
    parser.add_argument("--limit_pairs", type=int, default=1, help="デバッグ用ペア数制限")
    
    args = parser.parse_args()
    
    debug_print("=== Llama評価デバッグ開始 ===")
    debug_print(f"開始時刻: {datetime.now()}")
    
    # 環境デバッグ
    if not debug_environment():
        debug_print("環境デバッグに失敗しました", "ERROR")
        return 1
    
    # YAMLファイルデバッグ
    if not debug_yaml_loading(args.ground_truth_yaml):
        debug_print("YAML読み込みデバッグに失敗しました", "ERROR")
        return 1
    
    # CSVファイルデバッグ
    if not debug_csv_loading(args.pairs_csv, args.limit_pairs):
        debug_print("CSV読み込みデバッグに失敗しました", "ERROR")
        return 1
    
    # ファイル生成デバッグ
    if not debug_file_generation(args):
        debug_print("ファイル生成デバッグに失敗しました", "ERROR")
        return 1
    
    debug_print("=== すべてのデバッグテストが成功しました ===")
    debug_print("結果ファイルが生成されない原因は、上記のテストでは特定できませんでした。")
    debug_print("実際のLlama評価スクリプトの実行ログを確認してください。")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
