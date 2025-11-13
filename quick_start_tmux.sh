#!/bin/bash
# Tmux版クイックスタート（Ctrl+Aの問題を回避）

set -e

# デフォルト設定
export MODEL_NAME=${MODEL_NAME:-llama3.1:70b}
export LIMIT_PAIRS=${LIMIT_PAIRS:-100}

# システムスペック検出
CPU_CORES=$(nproc)
GPU_COUNT=$(nvidia-smi --list-gpus 2>/dev/null | wc -l || echo 0)

# 自動最適化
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

echo "🚀 Llama評価 - Tmux版クイックスタート"
echo "モデル: $MODEL_NAME"
echo "ペア数: $LIMIT_PAIRS"
echo "同時実行数: $MAX_CONCURRENT"
echo "GPU数: $GPU_COUNT"
echo ""
echo "💡 Tmuxの使い方:"
echo "  デタッチ: Ctrl+B → D"
echo "  再接続: tmux attach -t llama_XXXXXX"
echo "  セッション一覧: tmux ls"
echo ""

# Tmux確認
if ! command -v tmux &> /dev/null; then
    echo "❌ tmuxがインストールされていません"
    echo "   インストール: sudo apt-get install tmux"
    exit 1
fi

SESSION="llama_$(date +%H%M%S)"
DOCKER_CMD="MODEL_NAME=$MODEL_NAME MAX_CONCURRENT=$MAX_CONCURRENT OLLAMA_NUM_PARALLEL=$OLLAMA_NUM_PARALLEL LIMIT_PAIRS=$LIMIT_PAIRS docker-compose -f docker-compose-optimized.yml up --build"

echo "3秒後にTmuxセッション '$SESSION' を開始します..."
sleep 3

tmux new-session -d -s "$SESSION" bash -c "$DOCKER_CMD"

echo "✅ Tmuxセッション '$SESSION' を開始しました"
echo ""
echo "📝 次のステップ:"
echo "  1. セッションに接続: tmux attach -t $SESSION"
echo "  2. デタッチ: Ctrl+B を押してから D"
echo "  3. 再接続: tmux attach -t $SESSION"
echo ""






