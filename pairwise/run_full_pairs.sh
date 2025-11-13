#!/bin/bash
# 全ペア実行用スクリプト（LIMIT_PAIRSなし）

set -e

# デフォルト設定
export MODEL_NAME=${MODEL_NAME:-llama3.1:70b}
# LIMIT_PAIRSは設定しない = 全ペア実行

# システムスペック検出
CPU_CORES=$(nproc)
GPU_COUNT=$(nvidia-smi --list-gpus 2>/dev/null | wc -l || echo 0)

# 自動最適化（保守的な設定）
if [ $GPU_COUNT -ge 2 ]; then
    export MAX_CONCURRENT=${MAX_CONCURRENT:-6}
    export OLLAMA_NUM_PARALLEL=${OLLAMA_NUM_PARALLEL:-4}
elif [ $GPU_COUNT -eq 1 ]; then
    export MAX_CONCURRENT=${MAX_CONCURRENT:-4}
    export OLLAMA_NUM_PARALLEL=${OLLAMA_NUM_PARALLEL:-2}
else
    export MAX_CONCURRENT=${MAX_CONCURRENT:-2}
    export OLLAMA_NUM_PARALLEL=${OLLAMA_NUM_PARALLEL:-2}
fi

echo "🚀 Llama評価 - 全ペア実行"
echo "モデル: $MODEL_NAME"
echo "ペア数: 制限なし（全ペア実行）"
echo "同時実行数: $MAX_CONCURRENT"
echo "GPU数: $GPU_COUNT"
echo ""
echo "⚠️  注意: 全ペアを実行すると非常に時間がかかります"
echo ""

# CSVファイルのペア数を確認
CSV_FILE="results_wdc/run_1k_wdc/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv"
if [ -f "$CSV_FILE" ]; then
    TOTAL_PAIRS=$(tail -n +2 "$CSV_FILE" | wc -l)
    echo "📊 CSVファイル内のペア数: $TOTAL_PAIRS"
    
    # 推定実行時間を計算（1ペア約3-5秒と仮定）
    EST_TIME_MIN=$((TOTAL_PAIRS * 3 / 60))
    EST_TIME_MAX=$((TOTAL_PAIRS * 5 / 60))
    echo "⏱️  推定実行時間: 約 $EST_TIME_MIN ~ $EST_TIME_MAX 分"
    echo ""
fi

# Tmux確認
if ! command -v tmux &> /dev/null; then
    echo "❌ tmuxがインストールされていません"
    echo "   インストール: sudo apt-get install tmux"
    exit 1
fi

SESSION="llama_full_$(date +%H%M%S)"
DOCKER_CMD="MODEL_NAME=$MODEL_NAME MAX_CONCURRENT=$MAX_CONCURRENT OLLAMA_NUM_PARALLEL=$OLLAMA_NUM_PARALLEL docker-compose -f docker-compose-optimized.yml up --build"

echo "💡 Tmuxの使い方:"
echo "  デタッチ: Ctrl+B → D"
echo "  再接続: tmux attach -t $SESSION"
echo "  セッション一覧: tmux ls"
echo ""

# 確認プロンプト
if [ -t 0 ]; then
    read -p "全ペアの実行を開始しますか？ (y/N): " confirm
    if [ "$confirm" != "y" ] && [ "$confirm" != "Y" ]; then
        echo "キャンセルしました"
        exit 0
    fi
fi

echo "3秒後にTmuxセッション '$SESSION' を開始します..."
sleep 3

tmux new-session -d -s "$SESSION" bash -c "$DOCKER_CMD"

echo "✅ Tmuxセッション '$SESSION' を開始しました"
echo ""
echo "📝 次のステップ:"
echo "  1. セッションに接続: tmux attach -t $SESSION"
echo "  2. デタッチ: Ctrl+B を押してから D"
echo "  3. 再接続: tmux attach -t $SESSION"
echo "  4. 停止: docker-compose -f docker-compose-optimized.yml down"
echo ""



