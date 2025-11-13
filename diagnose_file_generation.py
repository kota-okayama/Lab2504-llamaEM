#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
結果ファイル生成の診断スクリプト

結果ファイルが生成されない問題の原因を特定するための包括的な診断を行います。
"""

import os
import sys
import time
import argparse
from datetime import datetime
from pathlib import Path

def print_section(title):
    """セクションタイトルを表示"""
    print(f"\n{'='*60}")
    print(f" {title}")
    print(f"{'='*60}")

def check_environment():
    """実行環境の確認"""
    print_section("実行環境の確認")
    
    print(f"Python バージョン: {sys.version}")
    print(f"現在の作業ディレクトリ: {os.getcwd()}")
    print(f"スクリプトの場所: {os.path.abspath(__file__)}")
    print(f"ユーザー: {os.getenv('USER', 'unknown')}")
    print(f"ホームディレクトリ: {os.path.expanduser('~')}")
    print(f"実行時刻: {datetime.now()}")

def check_file_paths(args):
    """ファイルパスの確認"""
    print_section("ファイルパスの確認")
    
    # 入力ファイルの確認
    files_to_check = [
        ("CSV候補ペア", args.pairs_csv),
        ("YAML正解データ", args.ground_truth_yaml),
    ]
    
    for name, path in files_to_check:
        print(f"\n{name}:")
        print(f"  パス: {path}")
        print(f"  絶対パス: {os.path.abspath(path)}")
        print(f"  存在: {os.path.exists(path)}")
        if os.path.exists(path):
            size = os.path.getsize(path)
            print(f"  サイズ: {size:,} bytes")
            print(f"  読み取り可能: {os.access(path, os.R_OK)}")
        else:
            print(f"  ❌ ファイルが見つかりません")

def check_output_directory():
    """出力ディレクトリの確認"""
    print_section("出力ディレクトリの確認")
    
    output_dir = "/Users/kasiwamochi/Document/Lab2501/results_wdc/run_1k_wdc/evaluation_results"
    
    print(f"出力ディレクトリ: {output_dir}")
    print(f"絶対パス: {os.path.abspath(output_dir)}")
    
    # ディレクトリの存在確認
    if os.path.exists(output_dir):
        print(f"✅ ディレクトリ存在: True")
        print(f"書き込み権限: {os.access(output_dir, os.W_OK)}")
        print(f"実行権限: {os.access(output_dir, os.X_OK)}")
        
        # ディレクトリ内のファイル数
        try:
            files = os.listdir(output_dir)
            print(f"既存ファイル数: {len(files)}")
            
            # 最新のファイルを表示
            if files:
                file_paths = [os.path.join(output_dir, f) for f in files]
                file_paths.sort(key=os.path.getmtime, reverse=True)
                print(f"最新ファイル: {os.path.basename(file_paths[0])}")
                print(f"最新ファイル更新時刻: {datetime.fromtimestamp(os.path.getmtime(file_paths[0]))}")
        except Exception as e:
            print(f"❌ ディレクトリ読み取りエラー: {e}")
    else:
        print(f"❌ ディレクトリ存在: False")
        
        # 親ディレクトリの確認
        parent_dir = os.path.dirname(output_dir)
        print(f"親ディレクトリ: {parent_dir}")
        print(f"親ディレクトリ存在: {os.path.exists(parent_dir)}")
        if os.path.exists(parent_dir):
            print(f"親ディレクトリ書き込み権限: {os.access(parent_dir, os.W_OK)}")

def test_file_creation():
    """ファイル作成テスト"""
    print_section("ファイル作成テスト")
    
    output_dir = "/Users/kasiwamochi/Document/Lab2501/results_wdc/run_1k_wdc/evaluation_results"
    
    try:
        # ディレクトリ作成
        os.makedirs(output_dir, exist_ok=True)
        print(f"✅ ディレクトリ作成成功: {output_dir}")
        
        # テストファイル作成
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        test_files = [
            (f"test_csv_{timestamp}.csv", "record_id_1,record_id_2,result\ntest1,test2,0.5\n"),
            (f"test_txt_{timestamp}.txt", f"テストレポート\n作成時刻: {datetime.now()}\n"),
        ]
        
        for filename, content in test_files:
            file_path = os.path.join(output_dir, filename)
            
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                
                # ファイル確認
                if os.path.exists(file_path):
                    size = os.path.getsize(file_path)
                    print(f"✅ {filename}: 作成成功 ({size} bytes)")
                    
                    # ファイル削除
                    os.remove(file_path)
                    print(f"✅ {filename}: 削除成功")
                else:
                    print(f"❌ {filename}: 作成されませんでした")
                    
            except Exception as e:
                print(f"❌ {filename}: 作成エラー - {e}")
                
    except Exception as e:
        print(f"❌ ディレクトリ作成エラー: {e}")

def check_previous_runs():
    """過去の実行結果の確認"""
    print_section("過去の実行結果の確認")
    
    output_dir = "/Users/kasiwamochi/Document/Lab2501/results_wdc/run_1k_wdc/evaluation_results"
    
    if not os.path.exists(output_dir):
        print("❌ 出力ディレクトリが存在しません")
        return
    
    try:
        files = os.listdir(output_dir)
        
        # Llamaファイルのフィルタリング
        llama_files = [f for f in files if 'llama' in f.lower()]
        
        print(f"総ファイル数: {len(files)}")
        print(f"Llama関連ファイル数: {len(llama_files)}")
        
        if llama_files:
            print("\n最近のLlama関連ファイル:")
            
            # ファイルを更新時刻でソート
            llama_paths = [os.path.join(output_dir, f) for f in llama_files]
            llama_paths.sort(key=os.path.getmtime, reverse=True)
            
            for i, file_path in enumerate(llama_paths[:5]):  # 最新5件
                filename = os.path.basename(file_path)
                size = os.path.getsize(file_path)
                mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                print(f"  {i+1}. {filename}")
                print(f"     サイズ: {size} bytes, 更新: {mtime}")
        else:
            print("❌ Llama関連ファイルが見つかりません")
            
    except Exception as e:
        print(f"❌ ファイル一覧取得エラー: {e}")

def check_script_execution():
    """スクリプト実行の確認"""
    print_section("スクリプト実行の確認")
    
    script_path = "/Users/kasiwamochi/Document/Lab2501/server_transfer_package/test_llama_evaluation_clean.py"
    
    print(f"スクリプトパス: {script_path}")
    print(f"スクリプト存在: {os.path.exists(script_path)}")
    
    if os.path.exists(script_path):
        size = os.path.getsize(script_path)
        mtime = datetime.fromtimestamp(os.path.getmtime(script_path))
        print(f"スクリプトサイズ: {size} bytes")
        print(f"スクリプト更新時刻: {mtime}")
        print(f"実行権限: {os.access(script_path, os.X_OK)}")

def main():
    parser = argparse.ArgumentParser(description="結果ファイル生成の診断")
    parser.add_argument("--pairs_csv", required=True, help="評価ペアのCSVファイルパス")
    parser.add_argument("--ground_truth_yaml", required=True, help="正解データのYAMLファイルパス")
    
    args = parser.parse_args()
    
    print("結果ファイル生成の診断を開始します...")
    
    # 各種チェックを実行
    check_environment()
    check_file_paths(args)
    check_output_directory()
    test_file_creation()
    check_previous_runs()
    check_script_execution()
    
    print_section("診断完了")
    print("診断が完了しました。")
    print("上記の情報を確認して、問題の原因を特定してください。")
    
    # 推奨事項
    print("\n【推奨事項】")
    print("1. 出力ディレクトリの権限を確認してください")
    print("2. ディスク容量を確認してください")
    print("3. スクリプトの実行ログを詳細に確認してください")
    print("4. 実行時のエラーメッセージがないか確認してください")

if __name__ == "__main__":
    main()
