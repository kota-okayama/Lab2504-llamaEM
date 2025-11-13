#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
推移律検証結果の分析スクリプト

JSONL形式の評価結果を読み込み、詳細な分析を実行します。
"""

import json
import argparse
from collections import defaultdict, Counter
import os


def load_jsonl_results(jsonl_path):
    """JSONL形式の結果ファイルを読み込む"""
    results = []
    with open(jsonl_path, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                results.append(json.loads(line))
    return results


def analyze_results(results):
    """結果を分析して統計情報を生成"""
    stats = {
        'total_anchors': len(results),
        'primary_selections': [],
        'final_selections': [],
        'violations_detected': 0,
        'records_excluded': 0,
        'violation_cases': [],
        'parse_attempts': defaultdict(int),
        'reasoning_keywords': defaultdict(int)
    }
    
    for result in results:
        # 一次選択数
        primary_selected = result.get('primary_selection', {}).get('selected', [])
        stats['primary_selections'].append(len(primary_selected))
        
        # 最終選択数
        final_selected = result.get('final_decision', {}).get('selected', [])
        stats['final_selections'].append(len(final_selected))
        
        # 推移律違反
        violations = result.get('transitivity_verification', {}).get('violations', [])
        if violations:
            stats['violations_detected'] += 1
            stats['violation_cases'].append({
                'anchor_id': result['anchor_id'],
                'violations': violations,
                'primary_count': len(primary_selected),
                'final_count': len(final_selected)
            })
        
        # 除外されたレコード数
        excluded = result.get('final_decision', {}).get('excluded', [])
        stats['records_excluded'] += len(excluded)
        
        # パース試行回数
        attempt = result.get('attempt', 1)
        stats['parse_attempts'][attempt] += 1
        
        # 理由からキーワード抽出（簡易版）
        reasoning = result.get('primary_selection', {}).get('reasoning', {})
        for reason_text in reasoning.values():
            if isinstance(reason_text, str):
                # 簡易的なキーワード抽出
                keywords = ['same', 'identical', 'similar', 'match', 'author', 
                           'title', 'isbn', 'year', 'different', 'variation']
                for keyword in keywords:
                    if keyword.lower() in reason_text.lower():
                        stats['reasoning_keywords'][keyword] += 1
    
    return stats


def print_analysis_report(stats):
    """分析結果をレポート形式で出力"""
    print("=" * 70)
    print("推移律検証評価 - 分析レポート")
    print("=" * 70)
    print()
    
    print(f"総アンカー数: {stats['total_anchors']}")
    print()
    
    print("--- 一次選択の統計 ---")
    if stats['primary_selections']:
        avg_primary = sum(stats['primary_selections']) / len(stats['primary_selections'])
        max_primary = max(stats['primary_selections'])
        min_primary = min(stats['primary_selections'])
        print(f"  平均選択数: {avg_primary:.2f}")
        print(f"  最大選択数: {max_primary}")
        print(f"  最小選択数: {min_primary}")
        
        # 分布
        selection_dist = Counter(stats['primary_selections'])
        print("  選択数分布:")
        for count in sorted(selection_dist.keys()):
            print(f"    {count}個選択: {selection_dist[count]}アンカー")
    print()
    
    print("--- 最終選択の統計 ---")
    if stats['final_selections']:
        avg_final = sum(stats['final_selections']) / len(stats['final_selections'])
        max_final = max(stats['final_selections'])
        min_final = min(stats['final_selections'])
        print(f"  平均選択数: {avg_final:.2f}")
        print(f"  最大選択数: {max_final}")
        print(f"  最小選択数: {min_final}")
        
        # 分布
        selection_dist = Counter(stats['final_selections'])
        print("  選択数分布:")
        for count in sorted(selection_dist.keys()):
            print(f"    {count}個選択: {selection_dist[count]}アンカー")
    print()
    
    print("--- 推移律違反の統計 ---")
    violation_rate = (stats['violations_detected'] / stats['total_anchors'] * 100 
                     if stats['total_anchors'] > 0 else 0)
    print(f"  違反検出数: {stats['violations_detected']}アンカー ({violation_rate:.1f}%)")
    print(f"  除外されたレコード総数: {stats['records_excluded']}")
    if stats['violations_detected'] > 0:
        avg_excluded = stats['records_excluded'] / stats['violations_detected']
        print(f"  違反あたり平均除外数: {avg_excluded:.2f}")
    print()
    
    print("--- 違反ケースの詳細（最大10件） ---")
    for i, case in enumerate(stats['violation_cases'][:10], 1):
        print(f"  [{i}] アンカー: {case['anchor_id']}")
        print(f"      一次選択: {case['primary_count']}個 → 最終選択: {case['final_count']}個")
        print(f"      違反数: {len(case['violations'])}")
        for violation in case['violations']:
            records = violation.get('records', [])
            desc = violation.get('description', 'N/A')
            print(f"        - レコード {records}: {desc[:60]}...")
    
    if len(stats['violation_cases']) > 10:
        print(f"  ... 他 {len(stats['violation_cases']) - 10} 件")
    print()
    
    print("--- パース試行回数の分布 ---")
    for attempt, count in sorted(stats['parse_attempts'].items()):
        print(f"  {attempt}回目で成功: {count}アンカー")
    print()
    
    print("--- 理由に含まれる主要キーワード（上位10件） ---")
    sorted_keywords = sorted(stats['reasoning_keywords'].items(), 
                            key=lambda x: x[1], reverse=True)
    for keyword, count in sorted_keywords[:10]:
        print(f"  {keyword}: {count}回")
    print()
    
    print("=" * 70)


def save_violation_cases(stats, output_path):
    """違反ケースを詳細に保存"""
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(stats['violation_cases'], f, ensure_ascii=False, indent=2)
    print(f"違反ケースを保存しました: {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description="推移律検証結果の分析スクリプト"
    )
    parser.add_argument(
        "results_file",
        help="分析対象のJSONLファイル"
    )
    parser.add_argument(
        "--save_violations",
        action="store_true",
        help="違反ケースを別ファイルに保存"
    )
    
    args = parser.parse_args()
    
    if not os.path.exists(args.results_file):
        print(f"エラー: ファイルが見つかりません: {args.results_file}")
        return
    
    print(f"結果ファイルを読み込み中: {args.results_file}")
    results = load_jsonl_results(args.results_file)
    print(f"読み込み完了: {len(results)}件")
    print()
    
    stats = analyze_results(results)
    print_analysis_report(stats)
    
    if args.save_violations and stats['violation_cases']:
        base_name = os.path.splitext(args.results_file)[0]
        violation_file = f"{base_name}_violations.json"
        save_violation_cases(stats, violation_file)


if __name__ == "__main__":
    main()
































