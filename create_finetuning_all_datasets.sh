#!/bin/bash
# 全データセットに対してファインチューニングデータを作成するスクリプト
# Docker内で実行: docker exec finetuning-llama bash /workspace/create_finetuning_all_datasets.sh [num_samples]
# 例: docker exec finetuning-llama bash /workspace/create_finetuning_all_datasets.sh 400

set -e

NUM_SAMPLES=${1:-100}
OUTPUT_BASE="/workspace/finetuning_data/ite0_${NUM_SAMPLES}samples"

mkdir -p "$OUTPUT_BASE"

echo "============================================================"
echo "全データセットのファインチューニングデータ作成"
echo "サンプル数: $NUM_SAMPLES"
echo "出力先: $OUTPUT_BASE"
echo "============================================================"

# --- 1. music ---
echo ""
echo "=== [1/4] music ==="
mkdir -p "$OUTPUT_BASE/music"
python3 /workspace/create_finetuning_from_evaluation_results.py \
    --evaluation_csv /workspace/results_music/run_2k_ite0_music/evaluation_results/llama_eval_llama3.1:8b_20251119_074618_details.csv \
    --ground_truth_yaml /workspace/benchmark/music_lepizig_20241024/2k/record.yml \
    --output_jsonl "$OUTPUT_BASE/music/finetuning_inconsistency_${NUM_SAMPLES}.jsonl" \
    --output_pairs_csv "$OUTPUT_BASE/music/selected_pairs_inconsistency_ite0.csv" \
    --data_type music \
    --num_samples $NUM_SAMPLES

# --- 2. person ---
echo ""
echo "=== [2/4] person ==="
mkdir -p "$OUTPUT_BASE/person"
python3 /workspace/create_finetuning_from_evaluation_results.py \
    --evaluation_csv /workspace/results_person/run_2k_ite0_person/evaluation_results/llama_eval_llama3.1:8b_20251119_101738_details.csv \
    --ground_truth_yaml /workspace/benchmark/persons_lepizig_20241024/2k/record.yml \
    --output_jsonl "$OUTPUT_BASE/person/finetuning_inconsistency_${NUM_SAMPLES}.jsonl" \
    --output_pairs_csv "$OUTPUT_BASE/person/selected_pairs_inconsistency_ite0.csv" \
    --data_type person \
    --num_samples $NUM_SAMPLES

# --- 3. walmart-amazon ---
echo ""
echo "=== [3/4] walmart-amazon ==="
mkdir -p "$OUTPUT_BASE/walmart_amazon"
python3 /workspace/create_finetuning_from_evaluation_results.py \
    --evaluation_csv /workspace/results_walmart-amazon/run_2k_ite0_walmart-amazon/evaluation_results/llama_eval_llama3.1:8b_20251119_121623_details.csv \
    --ground_truth_yaml /workspace/benchmark/product_walmart_amazon/2k/training_set_1.yml \
    --output_jsonl "$OUTPUT_BASE/walmart_amazon/finetuning_inconsistency_${NUM_SAMPLES}.jsonl" \
    --output_pairs_csv "$OUTPUT_BASE/walmart_amazon/selected_pairs_inconsistency_ite0.csv" \
    --data_type walmart_amazon_product \
    --num_samples $NUM_SAMPLES

# --- 4. wdc ---
echo ""
echo "=== [4/4] wdc ==="
mkdir -p "$OUTPUT_BASE/wdc"
python3 /workspace/create_finetuning_from_evaluation_results.py \
    --evaluation_csv /workspace/results_wdc/run_2k_ite0_wdc/evaluation_results/llama_eval_llama3.1:8b_20251119_142121_details.csv \
    --ground_truth_yaml /workspace/benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml \
    --output_jsonl "$OUTPUT_BASE/wdc/finetuning_inconsistency_${NUM_SAMPLES}.jsonl" \
    --output_pairs_csv "$OUTPUT_BASE/wdc/selected_pairs_inconsistency_ite0.csv" \
    --data_type wdc_product \
    --num_samples $NUM_SAMPLES

echo ""
echo "============================================================"
echo "全データセットの処理が完了しました"
echo "============================================================"
echo ""
echo "=== 出力ファイル一覧 ==="
find "$OUTPUT_BASE" -name "*.jsonl" -o -name "*.csv" | sort
echo ""
echo "=== 各ファイルの件数 ==="
for f in $(find "$OUTPUT_BASE" -name "*.jsonl"); do
    echo "$(basename $f): $(wc -l < $f) 件"
done




