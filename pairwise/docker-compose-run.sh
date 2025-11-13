#!/bin/bash
# Docker Compose実行スクリプト（全ペア実行・最適化設定）

set -e

echo "=========================================="
echo "  Llama評価 Docker Compose実行"
echo "=========================================="
echo ""

# === システム情報の取得 ===
CPU_CORES=$(nproc)
TOTAL_MEM_GB=$(free -g | awk '/^Mem:/{print $2}')
GPU_COUNT=$(nvidia-smi --list-gpus 2>/dev/null | wc -l || echo 0)

echo "📊 システム情報:"
echo "  CPU コア数: $CPU_CORES"
echo "  総メモリ: ${TOTAL_MEM_GB}GB"
echo "  GPU数: $GPU_COUNT"
if [ $GPU_COUNT -gt 0 ]; then
    echo "  GPU情報:"
    nvidia-smi --query-gpu=name,memory.total --format=csv,noheader | nl -v0 -s': GPU '
fi
echo ""

# === デフォルト設定（最適化済み） ===
export MODEL_NAME=${MODEL_NAME:-llama3.1:70b}
export MAX_CONCURRENT=${MAX_CONCURRENT:-8}
export OLLAMA_NUM_PARALLEL=${OLLAMA_NUM_PARALLEL:-6}
# LIMIT_PAIRSはデフォルトで設定しない = 全ペア実行

# === ファイルパス設定（カスタマイズ可能） ===
export PAIRS_CSV=${PAIRS_CSV:-results_wdc/run_1k_wdc/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv}
export GROUND_TRUTH_YAML=${GROUND_TRUTH_YAML:-benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml}
export OUTPUT_DIR=${OUTPUT_DIR:-results_wdc/run_1k_wdc/evaluation_results}

echo "⚙️  実行設定:"
echo "  モデル: $MODEL_NAME"
echo "  評価ペア数: ${LIMIT_PAIRS:-全ペア（制限なし）}"
echo "  同時実行数: $MAX_CONCURRENT"
echo "  Ollama並列処理数: $OLLAMA_NUM_PARALLEL"
echo ""
echo "📁 ファイルパス設定:"
echo "  候補ペアCSV: $PAIRS_CSV"
echo "  ベンチマークYML: $GROUND_TRUTH_YAML"
echo "  出力ディレクトリ: $OUTPUT_DIR"
echo ""

# === CSVファイルのペア数確認 ===
CSV_FILE="$PAIRS_CSV"
if [ -f "$CSV_FILE" ]; then
    TOTAL_PAIRS=$(tail -n +2 "$CSV_FILE" | wc -l)
    echo "📈 データ情報:"
    echo "  CSVファイル: $CSV_FILE"
    echo "  総ペア数: $TOTAL_PAIRS"
    
    # 推定実行時間を計算
    if [ -z "$LIMIT_PAIRS" ]; then
        PAIRS_TO_EVAL=$TOTAL_PAIRS
    else
        PAIRS_TO_EVAL=$LIMIT_PAIRS
    fi
    
    # 並列度に基づいた推定時間（秒/ペア）
    if [ $MAX_CONCURRENT -ge 8 ]; then
        TIME_PER_PAIR=2.5
    elif [ $MAX_CONCURRENT -ge 6 ]; then
        TIME_PER_PAIR=3.5
    else
        TIME_PER_PAIR=5
    fi
    
    EST_TIME_SEC=$(echo "$PAIRS_TO_EVAL * $TIME_PER_PAIR" | bc)
    EST_TIME_MIN=$(echo "$EST_TIME_SEC / 60" | bc)
    EST_TIME_HOUR=$(echo "scale=1; $EST_TIME_MIN / 60" | bc)
    
    echo "  評価するペア数: $PAIRS_TO_EVAL"
    echo "  推定実行時間: 約 ${EST_TIME_HOUR} 時間 (${EST_TIME_MIN} 分)"
    echo ""
else
    echo "⚠️  CSVファイルが見つかりません: $CSV_FILE"
    echo ""
fi

# === Docker Compose確認 ===
if ! command -v docker-compose &> /dev/null; then
    echo "❌ docker-composeがインストールされていません"
    exit 1
fi

if [ ! -f "docker-compose-optimized.yml" ]; then
    echo "❌ docker-compose-optimized.ymlが見つかりません"
    exit 1
fi

# === 実行前の確認 ===
echo "📝 実行コマンド:"
if [ -z "$LIMIT_PAIRS" ]; then
    echo "  MODEL_NAME=$MODEL_NAME \\"
    echo "  MAX_CONCURRENT=$MAX_CONCURRENT \\"
    echo "  OLLAMA_NUM_PARALLEL=$OLLAMA_NUM_PARALLEL \\"
    echo "  docker-compose -f docker-compose-optimized.yml up --build"
else
    echo "  MODEL_NAME=$MODEL_NAME \\"
    echo "  LIMIT_PAIRS=$LIMIT_PAIRS \\"
    echo "  MAX_CONCURRENT=$MAX_CONCURRENT \\"
    echo "  OLLAMA_NUM_PARALLEL=$OLLAMA_NUM_PARALLEL \\"
    echo "  docker-compose -f docker-compose-optimized.yml up --build"
fi
echo ""

# === 確認プロンプト ===
if [ -t 0 ]; then
    echo "⚠️  注意:"
    echo "  - このスクリプトはフォアグラウンドで実行されます"
    echo "  - バックグラウンド実行にはTmuxの使用を推奨します"
    echo ""
    read -p "実行を開始しますか？ (y/N): " confirm
    if [ "$confirm" != "y" ] && [ "$confirm" != "Y" ]; then
        echo "キャンセルしました"
        exit 0
    fi
    echo ""
fi

# === Docker Compose実行 ===
echo "🚀 Docker Compose実行開始..."
echo "開始時刻: $(date)"
echo ""

if [ -z "$LIMIT_PAIRS" ]; then
    MODEL_NAME=$MODEL_NAME \
    PAIRS_CSV=$PAIRS_CSV \
    GROUND_TRUTH_YAML=$GROUND_TRUTH_YAML \
    OUTPUT_DIR=$OUTPUT_DIR \
    MAX_CONCURRENT=$MAX_CONCURRENT \
    OLLAMA_NUM_PARALLEL=$OLLAMA_NUM_PARALLEL \
    docker-compose -f docker-compose-optimized.yml up --build
else
    MODEL_NAME=$MODEL_NAME \
    LIMIT_PAIRS=$LIMIT_PAIRS \
    PAIRS_CSV=$PAIRS_CSV \
    GROUND_TRUTH_YAML=$GROUND_TRUTH_YAML \
    OUTPUT_DIR=$OUTPUT_DIR \
    MAX_CONCURRENT=$MAX_CONCURRENT \
    OLLAMA_NUM_PARALLEL=$OLLAMA_NUM_PARALLEL \
    docker-compose -f docker-compose-optimized.yml up --build
fi

EXIT_CODE=$?

echo ""
echo "=========================================="
echo "終了時刻: $(date)"
echo "終了コード: $EXIT_CODE"
echo "=========================================="

if [ $EXIT_CODE -eq 0 ]; then
    echo "✅ 実行が正常に完了しました"
    echo ""
    echo "📁 結果ファイル:"
    ls -lh results/llama_eval_* 2>/dev/null || echo "  結果ファイルが見つかりません"
else
    echo "❌ 実行が異常終了しました"
fi

exit $EXIT_CODE

