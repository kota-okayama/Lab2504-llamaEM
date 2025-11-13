#!/usr/bin/env python3
"""
出力ディレクトリ指定機能のテストスクリプト
"""

import os
import subprocess
import tempfile
import shutil
from pathlib import Path

def test_output_dir_feature():
    """出力ディレクトリ指定機能をテストします"""
    
    print("🧪 出力ディレクトリ指定機能テスト開始")
    print("=" * 60)
    
    # 一時ディレクトリを作成
    with tempfile.TemporaryDirectory() as temp_dir:
        custom_output = os.path.join(temp_dir, "custom_results")
        
        print(f"📁 カスタム出力ディレクトリ: {custom_output}")
        
        # テスト実行コマンド
        cmd = [
            "python3", "test_llama_evaluation_clean.py",
            "--pairs_csv", "results_wdc/run_1k_wdc/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv",
            "--ground_truth_yaml", "benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml",
            "--model", "llama3.1",
            "--limit_pairs", "1",
            "--output_dir", custom_output
        ]
        
        print(f"🚀 実行コマンド:")
        print(f"   {' '.join(cmd)}")
        print()
        
        try:
            # スクリプト実行
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            
            print("📋 実行結果:")
            print(f"   終了コード: {result.returncode}")
            
            if result.stdout:
                print("   標準出力:")
                for line in result.stdout.split('\n')[:10]:  # 最初の10行のみ表示
                    print(f"     {line}")
                if len(result.stdout.split('\n')) > 10:
                    print("     ...")
            
            if result.stderr:
                print("   エラー出力:")
                for line in result.stderr.split('\n')[:5]:  # 最初の5行のみ表示
                    print(f"     {line}")
            
            # 結果ファイルの確認
            print(f"\n📁 カスタム出力ディレクトリの内容:")
            if os.path.exists(custom_output):
                files = os.listdir(custom_output)
                if files:
                    for file in files:
                        file_path = os.path.join(custom_output, file)
                        size = os.path.getsize(file_path)
                        print(f"   ✅ {file} ({size} bytes)")
                else:
                    print("   ❌ ファイルが見つかりません")
            else:
                print("   ❌ ディレクトリが作成されませんでした")
            
            # デフォルト出力ディレクトリの確認
            default_output = "results_wdc/run_1k_wdc/evaluation_results"
            print(f"\n📁 デフォルト出力ディレクトリの内容:")
            if os.path.exists(default_output):
                files = [f for f in os.listdir(default_output) if f.startswith("llama_eval_")]
                recent_files = sorted(files)[-3:] if files else []  # 最新3ファイル
                if recent_files:
                    for file in recent_files:
                        print(f"   📄 {file}")
                else:
                    print("   📄 関連ファイルなし")
            else:
                print("   ❌ ディレクトリが存在しません")
            
            return result.returncode == 0
            
        except subprocess.TimeoutExpired:
            print("❌ テスト実行がタイムアウトしました")
            return False
        except Exception as e:
            print(f"❌ テスト実行中にエラーが発生しました: {e}")
            return False

def test_default_behavior():
    """デフォルト動作（引数なし）をテストします"""
    
    print("\n🧪 デフォルト動作テスト開始")
    print("=" * 60)
    
    # テスト実行コマンド（output_dir指定なし）
    cmd = [
        "python3", "test_llama_evaluation_clean.py",
        "--pairs_csv", "results_wdc/run_1k_wdc/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv",
        "--ground_truth_yaml", "benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml",
        "--model", "llama3.1",
        "--limit_pairs", "1"
    ]
    
    print(f"🚀 実行コマンド:")
    print(f"   {' '.join(cmd)}")
    print()
    
    try:
        # スクリプト実行
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        
        print("📋 実行結果:")
        print(f"   終了コード: {result.returncode}")
        
        # 出力から保存先を抽出
        if "結果保存先:" in result.stdout:
            for line in result.stdout.split('\n'):
                if "結果保存先:" in line:
                    print(f"   {line}")
                    break
        
        return result.returncode == 0
        
    except subprocess.TimeoutExpired:
        print("❌ テスト実行がタイムアウトしました")
        return False
    except Exception as e:
        print(f"❌ テスト実行中にエラーが発生しました: {e}")
        return False

if __name__ == "__main__":
    print("🎯 出力ディレクトリ指定機能の総合テスト")
    print("=" * 80)
    
    # 前提条件の確認
    required_files = [
        "test_llama_evaluation_clean.py",
        "results_wdc/run_1k_wdc/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv",
        "benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml"
    ]
    
    print("📋 前提条件確認:")
    all_files_exist = True
    for file in required_files:
        exists = os.path.exists(file)
        print(f"   {'✅' if exists else '❌'} {file}")
        if not exists:
            all_files_exist = False
    
    if not all_files_exist:
        print("\n❌ 必要なファイルが見つかりません。テストを中止します。")
        exit(1)
    
    print("\n" + "=" * 80)
    
    # テスト実行
    test1_success = test_output_dir_feature()
    test2_success = test_default_behavior()
    
    # 結果サマリー
    print("\n" + "=" * 80)
    print("🎯 テスト結果サマリー")
    print("=" * 80)
    print(f"   カスタム出力ディレクトリテスト: {'✅ 成功' if test1_success else '❌ 失敗'}")
    print(f"   デフォルト動作テスト: {'✅ 成功' if test2_success else '❌ 失敗'}")
    
    if test1_success and test2_success:
        print("\n🎉 すべてのテストが成功しました！")
        print("   出力ディレクトリ指定機能は正常に動作しています。")
    else:
        print("\n⚠️ 一部のテストが失敗しました。")
        print("   ログを確認して問題を修正してください。")
    
    exit(0 if (test1_success and test2_success) else 1)
