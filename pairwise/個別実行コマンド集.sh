#!/bin/bash
# 個別実行コマンド集（コピー&ペーストで使用）

# ========================================
# 1. Bib Kyoto（書誌データ）
# ペア数: 7,527ペア
# ========================================

cd /home/okayama/server_transfer_package
tmux new -s llama_bib_kyoto

MODEL_NAME=llama3.1:8b \
PAIRS_CSV=results_bibkyoto/run_1k_ite0_kyoto/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv \
GROUND_TRUTH_YAML=benchmark/bib_kyoto_20241024/1k/record.yml \
OUTPUT_DIR=results_bibkyoto/run_1k_ite0_kyoto/evaluation_results \
MAX_CONCURRENT=8 \
OLLAMA_NUM_PARALLEL=6 \
docker-compose -f docker-compose-optimized.yml up --build

# Ctrl+B → D でデタッチ


# ========================================
# 2. Music Leipzig（音楽データ）
# ペア数: 7,316ペア
# ========================================

cd /home/okayama/server_transfer_package
tmux new -s llama_music

MODEL_NAME=llama3.1:8b \
PAIRS_CSV=results_music/run_1k_ite0_music/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv \
GROUND_TRUTH_YAML=benchmark/music_lepizig_20241024/1k/record.yml \
OUTPUT_DIR=results_music/run_1k_ite0_music/evaluation_results \
MAX_CONCURRENT=8 \
OLLAMA_NUM_PARALLEL=6 \
docker-compose -f docker-compose-optimized.yml up --build

# Ctrl+B → D でデタッチ


# ========================================
# 3. Persons Leipzig（人物データ）
# ペア数: 7,027ペア
# ========================================

cd /home/okayama/server_transfer_package
tmux new -s llama_persons

MODEL_NAME=llama3.1:8b \
PAIRS_CSV=results_person/run_1k_ite0_person/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv \
GROUND_TRUTH_YAML=benchmark/persons_lepizig_20241024/1k/record.yml \
OUTPUT_DIR=results_person/run_1k_ite0_person/evaluation_results \
MAX_CONCURRENT=8 \
OLLAMA_NUM_PARALLEL=6 \
docker-compose -f docker-compose-optimized.yml up --build

# Ctrl+B → D でデタッチ


# ========================================
# 4. Walmart-Amazon（商品データ）
# ペア数: 6,993ペア
# ========================================

cd /home/okayama/server_transfer_package
tmux new -s llama_walmart

MODEL_NAME=llama3.1:8b \
PAIRS_CSV=results_walmart-amazon/run_1k_ite0_walmart-amazon/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv \
GROUND_TRUTH_YAML=benchmark/product_walmart_amazon/1k/test_subset_1.yml \
OUTPUT_DIR=results_walmart-amazon/run_1k_ite0_walmart-amazon/evaluation_results \
MAX_CONCURRENT=8 \
OLLAMA_NUM_PARALLEL=6 \
docker-compose -f docker-compose-optimized.yml up --build

# Ctrl+B → D でデタッチ


# ========================================
# スクリプト版（より簡単）
# ========================================

# Bib Kyoto
cd /home/okayama/server_transfer_package
MODEL_NAME=llama3.1:8b \
PAIRS_CSV=results_bibkyoto/run_1k_ite0_kyoto/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv \
GROUND_TRUTH_YAML=benchmark/bib_kyoto_20241024/1k/record.yml \
OUTPUT_DIR=results_bibkyoto/run_1k_ite0_kyoto/evaluation_results \
./docker-compose-run-tmux.sh

# Music Leipzig
MODEL_NAME=llama3.1:8b \
PAIRS_CSV=results_music/run_1k_ite0_music/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv \
GROUND_TRUTH_YAML=benchmark/music_lepizig_20241024/1k/record.yml \
OUTPUT_DIR=results_music/run_1k_ite0_music/evaluation_results \
./docker-compose-run-tmux.sh

# Persons Leipzig
MODEL_NAME=llama3.1:8b \
PAIRS_CSV=results_person/run_1k_ite0_person/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv \
GROUND_TRUTH_YAML=benchmark/persons_lepizig_20241024/1k/record.yml \
OUTPUT_DIR=results_person/run_1k_ite0_person/evaluation_results \
./docker-compose-run-tmux.sh

# Walmart-Amazon
MODEL_NAME=llama3.1:8b \
PAIRS_CSV=results_walmart-amazon/run_1k_ite0_walmart-amazon/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv \
GROUND_TRUTH_YAML=benchmark/product_walmart_amazon/1k/test_subset_1.yml \
OUTPUT_DIR=results_walmart-amazon/run_1k_ite0_walmart-amazon/evaluation_results \
./docker-compose-run-tmux.sh


# ========================================
# テスト実行（10ペアのみ）
# ========================================

# Bib Kyoto - テスト
cd /home/okayama/server_transfer_package
MODEL_NAME=llama3.1:8b \
LIMIT_PAIRS=10 \
PAIRS_CSV=results_bibkyoto/run_1k_ite0_kyoto/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv \
GROUND_TRUTH_YAML=benchmark/bib_kyoto_20241024/1k/record.yml \
OUTPUT_DIR=results_bibkyoto/run_1k_ite0_kyoto/evaluation_results \
./docker-compose-run-tmux.sh





































