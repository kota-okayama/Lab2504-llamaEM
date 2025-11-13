#!/bin/bash

# クエリオプティマイザーのテスト実行スクリプト
# 50件の矛盾のみを修正してテスト

echo "===== クエリオプティマイザー テスト実行 ====="
echo ""
echo "設定:"
echo "  モデル: llama3.1:8b"
echo "  データセット: music (1k)"
echo "  修正数: 50件（テスト用）"
echo "  並列度: 5"
echo ""

# Dockerビルドと実行
MAX_CORRECTIONS=50 \
MODEL=llama3.1:8b \
DATA_TYPE=music \
MAX_CONCURRENT=5 \
SELECTING_RESULTS=results_music/run_1k_ite0_music/evaluation_results/transitivity_eval_llama3.1_8b_20251028_034205.jsonl \
KNN_GRAPH=results_music/run_1k_ite0_music/graphs/knn_graph_full_k10.json \
GROUND_TRUTH_YAML=benchmark/music_lepizig_20241024/1k/record.yml \
docker-compose -f docker-compose-optimizer.yml up --build

echo ""
echo "===== 実行完了 ====="
echo ""

# 結果を表示
if [ -d "optimization_results" ]; then
    echo "生成されたファイル:"
    ls -lh optimization_results/ | tail -n +2
    echo ""
    
    # 最新のレポートを表示
    LATEST_REPORT=$(ls -t optimization_results/*_report.txt 2>/dev/null | head -n 1)
    if [ -f "$LATEST_REPORT" ]; then
        echo "===== レポート概要 ====="
        head -n 50 "$LATEST_REPORT"
    fi
else
    echo "警告: optimization_resultsディレクトリが見つかりません"
fi















