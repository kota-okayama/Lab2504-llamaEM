#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
結果ファイル問題の分析スクリプト

ユーザーが「結果ファイルが生成されない」と報告した問題を詳細に分析します。
"""

import os
import sys
import argparse
from datetime import datetime, timedelta
from pathlib import Path

def print_header(title):
    """ヘッダーを表示"""
    print(f"\n{'='*70}")
    print(f" {title}")
    print(f"{'='*70}")

def analyze_recent_files():
    """最近のファイル生成状況を分析"""
    print_header("最近のファイル生成状況の分析")
    
    output_dir = "/Users/kasiwamochi/Document/Lab2501/results_wdc/run_1k_wdc/evaluation_results"
    
    if not os.path.exists(output_dir):
        print("❌ 出力ディレクトリが存在しません")
        return
    
    try:
        files = os.listdir(output_dir)
        
        # 現在時刻
        now = datetime.now()
        
        # 時間範囲別にファイルを分類
        time_ranges = [
            ("過去1時間", timedelta(hours=1)),
            ("過去6時間", timedelta(hours=6)),
            ("過去24時間", timedelta(days=1)),
            ("過去1週間", timedelta(weeks=1)),
        ]
        
        print(f"総ファイル数: {len(files)}")
        print(f"現在時刻: {now}")
        
        for range_name, delta in time_ranges:
            cutoff_time = now - delta
            recent_files = []
            
            for filename in files:
                file_path = os.path.join(output_dir, filename)
                mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                
                if mtime >= cutoff_time:
                    size = os.path.getsize(file_path)
                    recent_files.append((filename, mtime, size))
            
            print(f"\n{range_name}以内に作成されたファイル: {len(recent_files)} 件")
            
            if recent_files:
                # 時刻でソート
                recent_files.sort(key=lambda x: x[1], reverse=True)
                
                for i, (filename, mtime, size) in enumerate(recent_files[:5]):
                    print(f"  {i+1}. {filename}")
                    print(f"     作成時刻: {mtime}")
                    print(f"     サイズ: {size} bytes")
                    
                    # Llamaファイルかどうか
                    if 'llama' in filename.lower():
                        print(f"     🦙 Llamaファイル")
                    
                    print()
    
    except Exception as e:
        print(f"❌ ファイル分析エラー: {e}")

def check_expected_vs_actual():
    """期待されるファイルと実際のファイルを比較"""
    print_header("期待されるファイルと実際のファイルの比較")
    
    output_dir = "/Users/kasiwamochi/Document/Lab2501/results_wdc/run_1k_wdc/evaluation_results"
    
    # 期待されるファイルパターン
    expected_patterns = [
        "llama_eval_*.csv",
        "llama_eval_*.txt",
        "*_details.csv",
        "*_report.txt",
    ]
    
    print("期待されるファイルパターン:")
    for pattern in expected_patterns:
        print(f"  - {pattern}")
    
    if not os.path.exists(output_dir):
        print("❌ 出力ディレクトリが存在しません")
        return
    
    try:
        files = os.listdir(output_dir)
        
        # パターンマッチング
        import fnmatch
        
        for pattern in expected_patterns:
            matching_files = [f for f in files if fnmatch.fnmatch(f, pattern)]
            print(f"\n'{pattern}' にマッチするファイル: {len(matching_files)} 件")
            
            if matching_files:
                # 最新の3件を表示
                file_paths = [os.path.join(output_dir, f) for f in matching_files]
                file_paths.sort(key=os.path.getmtime, reverse=True)
                
                for i, file_path in enumerate(file_paths[:3]):
                    filename = os.path.basename(file_path)
                    size = os.path.getsize(file_path)
                    mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                    print(f"  {i+1}. {filename} ({size} bytes, {mtime})")
            else:
                print(f"  ❌ マッチするファイルがありません")
    
    except Exception as e:
        print(f"❌ パターンマッチングエラー: {e}")

def analyze_file_content():
    """最新のファイル内容を分析"""
    print_header("最新ファイル内容の分析")
    
    output_dir = "/Users/kasiwamochi/Document/Lab2501/results_wdc/run_1k_wdc/evaluation_results"
    
    if not os.path.exists(output_dir):
        print("❌ 出力ディレクトリが存在しません")
        return
    
    try:
        files = os.listdir(output_dir)
        llama_files = [f for f in files if 'llama' in f.lower()]
        
        if not llama_files:
            print("❌ Llamaファイルが見つかりません")
            return
        
        # 最新のLlamaファイルを取得
        llama_paths = [os.path.join(output_dir, f) for f in llama_files]
        llama_paths.sort(key=os.path.getmtime, reverse=True)
        
        # CSVとTXTファイルを分析
        for file_path in llama_paths[:4]:  # 最新4件
            filename = os.path.basename(file_path)
            size = os.path.getsize(file_path)
            mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
            
            print(f"\n📄 {filename}")
            print(f"   サイズ: {size} bytes")
            print(f"   更新時刻: {mtime}")
            
            # ファイル内容の先頭を表示
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read(200)  # 最初の200文字
                    lines = content.split('\n')
                    print(f"   内容 (最初の{min(3, len(lines))}行):")
                    for i, line in enumerate(lines[:3]):
                        if line.strip():
                            print(f"     {i+1}: {line[:60]}{'...' if len(line) > 60 else ''}")
                
                # ファイルが空でないかチェック
                if size == 0:
                    print(f"   ⚠️  ファイルが空です")
                elif size < 50:
                    print(f"   ⚠️  ファイルサイズが小さすぎます")
                else:
                    print(f"   ✅ ファイルサイズは正常です")
                    
            except Exception as e:
                print(f"   ❌ ファイル読み取りエラー: {e}")
    
    except Exception as e:
        print(f"❌ ファイル内容分析エラー: {e}")

def check_execution_history():
    """実行履歴の確認"""
    print_header("実行履歴の確認")
    
    # キャッシュファイルの確認
    cache_file = "/Users/kasiwamochi/Document/Lab2501/llama_evaluation_cache.pkl"
    
    print(f"キャッシュファイル: {cache_file}")
    print(f"キャッシュファイル存在: {os.path.exists(cache_file)}")
    
    if os.path.exists(cache_file):
        size = os.path.getsize(cache_file)
        mtime = datetime.fromtimestamp(os.path.getmtime(cache_file))
        print(f"キャッシュファイルサイズ: {size} bytes")
        print(f"キャッシュファイル更新時刻: {mtime}")
        
        # キャッシュ内容の確認
        try:
            import pickle
            with open(cache_file, 'rb') as f:
                cache_data = pickle.load(f)
            print(f"キャッシュエントリ数: {len(cache_data)}")
            
            if cache_data:
                print("キャッシュの最新エントリ:")
                for i, key in enumerate(list(cache_data.keys())[:3]):
                    print(f"  {i+1}. {key}")
        except Exception as e:
            print(f"❌ キャッシュ読み取りエラー: {e}")

def provide_recommendations():
    """推奨事項の提供"""
    print_header("問題解決の推奨事項")
    
    print("🔍 問題の可能性:")
    print("1. ファイルは実際に生成されているが、期待される場所にない")
    print("2. ファイル名のパターンが期待と異なる")
    print("3. ファイルは生成されているが、サイズが小さすぎて見落としている")
    print("4. 実行時にエラーが発生しているが、気づいていない")
    print("5. 複数の出力ディレクトリが存在し、間違った場所を確認している")
    
    print("\n💡 解決策:")
    print("1. 実行時の詳細ログを確認する")
    print("2. ファイル生成の直後に ls コマンドで確認する")
    print("3. find コマンドで全体的にファイルを検索する")
    print("4. スクリプトにより詳細なデバッグ出力を追加する")
    print("5. 実行前後でディレクトリの変更を比較する")
    
    print("\n🚀 次のステップ:")
    print("1. スクリプト実行直後に以下のコマンドを実行:")
    print("   ls -la /Users/kasiwamochi/Document/Lab2501/results_wdc/run_1k_wdc/evaluation_results/")
    print("2. ファイル生成の詳細ログを有効にする")
    print("3. 実行中のエラーメッセージを注意深く確認する")

def main():
    print("結果ファイル問題の詳細分析を開始します...")
    
    analyze_recent_files()
    check_expected_vs_actual()
    analyze_file_content()
    check_execution_history()
    provide_recommendations()
    
    print_header("分析完了")
    print("分析が完了しました。")
    print("上記の情報を基に、問題の原因を特定してください。")

if __name__ == "__main__":
    main()
