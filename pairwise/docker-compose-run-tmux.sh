#!/bin/bash
# Docker Compose実行スクリプト（Tmux版・バックグラウンド実行）

set -e

echo "=========================================="
echo "  Llama評価 Docker Compose実行（Tmux版）"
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

# === Tmux確認 ===
if ! command -v tmux &> /dev/null; then
    echo "❌ tmuxがインストールされていません"
    echo "   インストール: sudo apt-get install tmux"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ docker-composeがインストールされていません"
    exit 1
fi

if [ ! -f "docker-compose-optimized.yml" ]; then
    echo "❌ docker-compose-optimized.ymlが見つかりません"
    exit 1
fi

# === Tmuxセッション名の生成 ===
SESSION="llama_$(date +%m%d_%H%M%S)"

# === 実行コマンドの構築 ===
if [ -z "$LIMIT_PAIRS" ]; then
    DOCKER_CMD="MODEL_NAME=$MODEL_NAME PAIRS_CSV=$PAIRS_CSV GROUND_TRUTH_YAML=$GROUND_TRUTH_YAML OUTPUT_DIR=$OUTPUT_DIR MAX_CONCURRENT=$MAX_CONCURRENT OLLAMA_NUM_PARALLEL=$OLLAMA_NUM_PARALLEL docker-compose -f docker-compose-optimized.yml up --build"
else
    DOCKER_CMD="MODEL_NAME=$MODEL_NAME LIMIT_PAIRS=$LIMIT_PAIRS PAIRS_CSV=$PAIRS_CSV GROUND_TRUTH_YAML=$GROUND_TRUTH_YAML OUTPUT_DIR=$OUTPUT_DIR MAX_CONCURRENT=$MAX_CONCURRENT OLLAMA_NUM_PARALLEL=$OLLAMA_NUM_PARALLEL docker-compose -f docker-compose-optimized.yml up --build"
fi

echo "📝 実行コマンド:"
echo "  $DOCKER_CMD"
echo ""

echo "💡 Tmuxの使い方:"
echo "  デタッチ（切断）: Ctrl+B → D"
echo "  再接続: tmux attach -t $SESSION"
echo "  セッション一覧: tmux ls"
echo ""

echo "📊 監視コマンド:"
echo "  GPU使用率: watch -n 1 nvidia-smi"
echo "  Dockerログ: docker logs -f llama-entity-matching-optimized"
echo "  結果確認: ls -lh results/"
echo ""

# === 確認プロンプト ===
if [ -t 0 ]; then
    read -p "Tmuxセッションで実行を開始しますか？ (y/N): " confirm
    if [ "$confirm" != "y" ] && [ "$confirm" != "Y" ]; then
        echo "キャンセルしました"
        exit 0
    fi
    echo ""
fi

# === Tmuxセッション開始 ===
echo "🚀 Tmuxセッション '$SESSION' を開始します..."
sleep 2

tmux new-session -d -s "$SESSION" bash -c "$DOCKER_CMD"

echo ""
echo "✅ Tmuxセッション '$SESSION' を開始しました！"
echo ""
echo "=========================================="
echo "  次のステップ"
echo "=========================================="
echo ""
echo "1️⃣  セッションに接続して実行状況を確認:"
echo "   tmux attach -t $SESSION"
echo ""
echo "2️⃣  デタッチしてバックグラウンド化:"
echo "   Ctrl+B を押してから D を押す"
echo ""
echo "3️⃣  別のターミナルでGPU監視（オプション）:"
echo "   watch -n 1 nvidia-smi"
echo ""
echo "4️⃣  実行状況の再確認:"
echo "   tmux attach -t $SESSION"
echo ""
echo "5️⃣  完了後に結果確認:"
echo "   ls -lh results/"
echo "   cat results/llama_eval_*_report.txt"
echo ""
echo "6️⃣  停止が必要な場合:"
echo "   docker-compose -f docker-compose-optimized.yml down"
echo ""
echo "=========================================="
echo ""
echo "🎉 バックグラウンドで実行中！"
echo "   WIFI切断してもOKです。"
echo ""

