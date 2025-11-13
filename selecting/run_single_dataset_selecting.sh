#!/bin/bash
# 単一データセットをSelecting戦略で実行するスクリプト
# 使用例: ./run_single_dataset_selecting.sh bib

set -e

cd /home/okayama/server_transfer_package

# データセット名を引数から取得
DATASET=${1:-wdc}

echo "=========================================="
echo "  Selecting戦略実行: $DATASET"
echo "  開始時刻: $(date)"
echo "=========================================="
echo ""

# データセットごとの設定
case $DATASET in
  bib|bibkyoto)
    echo "📚 Bib Kyoto データセット"
    MODEL_BEFORE=llama3.1:8b
    MODEL_AFTER=llama3.1:70b
    CANDIDATES_JSON=results_bibkyoto/run_1k_ite0_kyoto/graphs/knn_graph_full_k10.json
    GROUND_TRUTH_YAML=benchmark/bib_kyoto_20241024/1k/record.yml
    DATA_TYPE=bib
    ;;
    
  music)
    echo "🎵 Music Leipzig データセット"
    MODEL_BEFORE=llama3.1:8b
    MODEL_AFTER=llama3.1:70b
    CANDIDATES_JSON=results_music/run_1k_ite0_music/graphs/knn_graph_full_k10.json
    GROUND_TRUTH_YAML=benchmark/music_lepizig_20241024/1k/record.yml
    DATA_TYPE=music
    ;;
    
  person|persons)
    echo "👤 Persons Leipzig データセット"
    MODEL_BEFORE=llama3.1:8b
    MODEL_AFTER=llama3.1:70b
    CANDIDATES_JSON=results_person/run_1k_ite0_person/graphs/knn_graph_full_k10.json
    GROUND_TRUTH_YAML=benchmark/persons_lepizig_20241024/1k/record.yml
    DATA_TYPE=person
    ;;
    
  walmart|walmart-amazon)
    echo "🛒 Walmart-Amazon データセット"
    MODEL_BEFORE=llama3.1:8b
    MODEL_AFTER=llama3.1:70b
    CANDIDATES_JSON=results_walmart-amazon/run_1k_ite0_walmart-amazon/graphs/knn_graph_full_k10.json
    GROUND_TRUTH_YAML=benchmark/product_walmart_amazon/1k/test_subset_1.yml
    DATA_TYPE=walmart_amazon_product
    ;;
    
  wdc)
    echo "🏪 WDC データセット"
    MODEL_BEFORE=llama3.1:8b
    MODEL_AFTER=llama3.1:70b
    CANDIDATES_JSON=results_wdc/run_1k_ite0_wdc/graphs/knn_graph_full_k10.json
    GROUND_TRUTH_YAML=benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml
    DATA_TYPE=wdc_product
    ;;
    
  *)
    echo "❌ エラー: 不明なデータセット '$DATASET'"
    echo ""
    echo "使用可能なデータセット:"
    echo "  - bib (bibkyoto)"
    echo "  - music"
    echo "  - person (persons)"
    echo "  - walmart (walmart-amazon)"
    echo "  - wdc"
    echo ""
    echo "使用例: ./run_single_dataset_selecting.sh bib"
    exit 1
    ;;
esac

echo "設定:"
echo "  MODEL_BEFORE: $MODEL_BEFORE"
echo "  MODEL_AFTER: $MODEL_AFTER"
echo "  CANDIDATES_JSON: $CANDIDATES_JSON"
echo "  GROUND_TRUTH_YAML: $GROUND_TRUTH_YAML"
echo "  DATA_TYPE: $DATA_TYPE"
echo ""

# Docker Composeで実行
MODEL_BEFORE=$MODEL_BEFORE \
MODEL_AFTER=$MODEL_AFTER \
CANDIDATES_JSON=$CANDIDATES_JSON \
GROUND_TRUTH_YAML=$GROUND_TRUTH_YAML \
DATA_TYPE=$DATA_TYPE \
MAX_CONCURRENT=5 \
OLLAMA_NUM_PARALLEL=4 \
docker-compose -f docker-compose-selecting.yml up --build

echo ""
echo "✅ $DATASET データセット完了"
echo "  完了時刻: $(date)"
echo ""


































