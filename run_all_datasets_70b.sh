#!/bin/bash
# 全データセットを順番に実行するコマンド集（70bモデル版）
# tmuxセッション内で実行してください

set -e

cd /home/okayama/server_transfer_package

echo "=========================================="
echo "  全データセット順次実行（70bモデル）"
echo "  開始時刻: $(date)"
echo "=========================================="
echo ""
echo "⚠️  注意: llama3.1:70bは約40GBのディスク容量が必要です"
echo "   初回実行時はモデルのダウンロードに30-60分かかります"
echo ""

# === 1. Bib Kyoto ===
echo "=========================================="
echo "  [1/5] Bib Kyoto 実行開始（70bモデル）"
echo "  開始時刻: $(date)"
echo "=========================================="
echo ""

MODEL_NAME=llama3.1:70b \
PAIRS_CSV=results_bibkyoto/run_1k_ite0_kyoto/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv \
GROUND_TRUTH_YAML=benchmark/bib_kyoto_20241024/1k/record.yml \
OUTPUT_DIR=results_bibkyoto/run_1k_ite0_kyoto/evaluation_results \
MAX_CONCURRENT=4 \
OLLAMA_NUM_PARALLEL=2 \
docker-compose -f docker-compose-optimized.yml up --build

echo ""
echo "✅ [1/5] Bib Kyoto 完了"
echo "  完了時刻: $(date)"
echo ""
sleep 5

# === 2. Music Leipzig ===
echo "=========================================="
echo "  [2/5] Music Leipzig 実行開始（70bモデル）"
echo "  開始時刻: $(date)"
echo "=========================================="
echo ""

MODEL_NAME=llama3.1:70b \
PAIRS_CSV=results_music/run_1k_ite0_music/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv \
GROUND_TRUTH_YAML=benchmark/music_lepizig_20241024/1k/record.yml \
OUTPUT_DIR=results_music/run_1k_ite0_music/evaluation_results \
MAX_CONCURRENT=4 \
OLLAMA_NUM_PARALLEL=2 \
docker-compose -f docker-compose-optimized.yml up --build

echo ""
echo "✅ [2/5] Music Leipzig 完了"
echo "  完了時刻: $(date)"
echo ""
sleep 5

# === 3. Persons Leipzig ===
echo "=========================================="
echo "  [3/5] Persons Leipzig 実行開始（70bモデル）"
echo "  開始時刻: $(date)"
echo "=========================================="
echo ""

MODEL_NAME=llama3.1:70b \
PAIRS_CSV=results_person/run_1k_ite0_person/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv \
GROUND_TRUTH_YAML=benchmark/persons_lepizig_20241024/1k/record.yml \
OUTPUT_DIR=results_person/run_1k_ite0_person/evaluation_results \
MAX_CONCURRENT=4 \
OLLAMA_NUM_PARALLEL=2 \
docker-compose -f docker-compose-optimized.yml up --build

echo ""
echo "✅ [3/5] Persons Leipzig 完了"
echo "  完了時刻: $(date)"
echo ""
sleep 5

# === 4. Walmart-Amazon ===
echo "=========================================="
echo "  [4/5] Walmart-Amazon 実行開始（70bモデル）"
echo "  開始時刻: $(date)"
echo "=========================================="
echo ""

MODEL_NAME=llama3.1:70b \
PAIRS_CSV=results_walmart-amazon/run_1k_ite0_walmart-amazon/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv \
GROUND_TRUTH_YAML=benchmark/product_walmart_amazon/1k/test_subset_1.yml \
OUTPUT_DIR=results_walmart-amazon/run_1k_ite0_walmart-amazon/evaluation_results \
MAX_CONCURRENT=4 \
OLLAMA_NUM_PARALLEL=2 \
docker-compose -f docker-compose-optimized.yml up --build

echo ""
echo "✅ [4/5] Walmart-Amazon 完了"
echo "  完了時刻: $(date)"
echo ""
sleep 5

# === 5. WDC ===
echo "=========================================="
echo "  [5/5] WDC 実行開始（70bモデル）"
echo "  開始時刻: $(date)"
echo "=========================================="
echo ""

MODEL_NAME=llama3.1:70b \
PAIRS_CSV=results_wdc/run_1k_ite0_wdc/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv \
GROUND_TRUTH_YAML=benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml \
OUTPUT_DIR=results_wdc/run_1k_ite0_wdc/evaluation_results \
MAX_CONCURRENT=4 \
OLLAMA_NUM_PARALLEL=2 \
docker-compose -f docker-compose-optimized.yml up --build

echo ""
echo "✅ [5/5] WDC 完了"
echo "  完了時刻: $(date)"
echo ""

# === 完了メッセージ ===
echo ""
echo "=========================================="
echo "  🎉 全データセット実行完了！（70bモデル）"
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
echo "📊 使用モデル: llama3.1:70b"
echo ""




































