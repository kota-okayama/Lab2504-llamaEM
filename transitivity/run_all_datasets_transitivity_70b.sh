#!/bin/bash
# 全データセットを推移律検証で順番に実行するスクリプト（70bモデル用）
# tmuxセッション内で実行してください

set -e

cd /home/okayama/server_transfer_package

echo "=========================================="
echo "  全データセット順次実行（推移律検証）- 70bモデル"
echo "  開始時刻: $(date)"
echo "=========================================="
echo ""

# === 1. Bib Kyoto ===
echo "=========================================="
echo "  [1/5] Bib Kyoto 実行開始"
echo "  開始時刻: $(date)"
echo "=========================================="
echo ""

MODEL=llama3.1:70b \
CANDIDATES_JSON=results_bibkyoto/run_1k_ite0_kyoto/graphs/knn_graph_full_k10.json \
GROUND_TRUTH_YAML=benchmark/bib_kyoto_20241024/1k/record.yml \
DATA_TYPE=bib \
MAX_CONCURRENT=3 \
OLLAMA_NUM_PARALLEL=2 \
docker compose -f docker-compose-transitivity.yml up --build

echo ""
echo "✅ [1/5] Bib Kyoto 完了"
echo "  完了時刻: $(date)"
echo ""
sleep 5

# コンテナを停止
docker compose -f docker-compose-transitivity.yml down

# === 2. Music Leipzig ===
echo "=========================================="
echo "  [2/5] Music Leipzig 実行開始"
echo "  開始時刻: $(date)"
echo "=========================================="
echo ""

MODEL=llama3.1:70b \
CANDIDATES_JSON=results_music/run_1k_ite0_music/graphs/knn_graph_full_k10.json \
GROUND_TRUTH_YAML=benchmark/music_lepizig_20241024/1k/record.yml \
DATA_TYPE=music \
MAX_CONCURRENT=3 \
OLLAMA_NUM_PARALLEL=2 \
docker compose -f docker-compose-transitivity.yml up --build

echo ""
echo "✅ [2/5] Music Leipzig 完了"
echo "  完了時刻: $(date)"
echo ""
sleep 5

# コンテナを停止
docker compose -f docker-compose-transitivity.yml down

# === 3. Persons Leipzig ===
echo "=========================================="
echo "  [3/5] Persons Leipzig 実行開始"
echo "  開始時刻: $(date)"
echo "=========================================="
echo ""

MODEL=llama3.1:70b \
CANDIDATES_JSON=results_person/run_1k_ite0_person/graphs/knn_graph_full_k10.json \
GROUND_TRUTH_YAML=benchmark/persons_lepizig_20241024/1k/record.yml \
DATA_TYPE=person \
MAX_CONCURRENT=3 \
OLLAMA_NUM_PARALLEL=2 \
docker compose -f docker-compose-transitivity.yml up --build

echo ""
echo "✅ [3/5] Persons Leipzig 完了"
echo "  完了時刻: $(date)"
echo ""
sleep 5

# コンテナを停止
docker compose -f docker-compose-transitivity.yml down

# === 4. Walmart-Amazon ===
echo "=========================================="
echo "  [4/5] Walmart-Amazon 実行開始"
echo "  開始時刻: $(date)"
echo "=========================================="
echo ""

MODEL=llama3.1:70b \
CANDIDATES_JSON=results_walmart-amazon/run_1k_ite0_walmart-amazon/graphs/knn_graph_full_k10.json \
GROUND_TRUTH_YAML=benchmark/product_walmart_amazon/1k/test_subset_1.yml \
DATA_TYPE=walmart_amazon_product \
MAX_CONCURRENT=3 \
OLLAMA_NUM_PARALLEL=2 \
docker compose -f docker-compose-transitivity.yml up --build

echo ""
echo "✅ [4/5] Walmart-Amazon 完了"
echo "  完了時刻: $(date)"
echo ""
sleep 5

# コンテナを停止
docker compose -f docker-compose-transitivity.yml down

# === 5. WDC ===
echo "=========================================="
echo "  [5/5] WDC 実行開始"
echo "  開始時刻: $(date)"
echo "=========================================="
echo ""

MODEL=llama3.1:70b \
CANDIDATES_JSON=results_wdc/run_1k_ite0_wdc/graphs/knn_graph_full_k10.json \
GROUND_TRUTH_YAML=benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml \
DATA_TYPE=wdc_product \
MAX_CONCURRENT=3 \
OLLAMA_NUM_PARALLEL=2 \
docker compose -f docker-compose-transitivity.yml up --build

echo ""
echo "✅ [5/5] WDC 完了"
echo "  完了時刻: $(date)"
echo ""

# コンテナを停止
docker compose -f docker-compose-transitivity.yml down

# === 完了メッセージ ===
echo ""
echo "=========================================="
echo "  🎉 全データセット実行完了！（推移律検証 - 70bモデル）"
echo "  完了時刻: $(date)"
echo "=========================================="
echo ""
echo "結果確認:"
echo "  1. Bib Kyoto: results_bibkyoto/run_1k_ite0_kyoto/evaluation_results/"
echo "  2. Music Leipzig: results_music/run_1k_ite0_music/evaluation_results/"
echo "  3. Persons Leipzig: results_person/run_1k_ite0_person/evaluation_results/"
echo "  4. Walmart-Amazon: results_walmart-amazon/run_1k_ite0_walmart-amazon/evaluation_results/"
echo "  5. WDC: results_wdc/run_1k_ite0_wdc/evaluation_results/"
echo ""
echo "生成されるファイル:"
echo "  - transitivity_eval_llama3.1_70b_<timestamp>.jsonl"
echo "  - transitivity_eval_llama3.1_70b_<timestamp>_violations.json"
echo ""
echo "分析コマンド:"
echo "  python3 analyze_transitivity_results.py <結果ファイル> --save_violations"
echo ""










