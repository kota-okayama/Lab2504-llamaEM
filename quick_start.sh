#!/bin/bash
# クイックスタート: 1コマンドでバックグラウンド実行

# 使い方:
# ./quick_start.sh                    # デフォルト設定で実行
# ./quick_start.sh screen             # Screenで実行
# ./quick_start.sh tmux               # Tmuxで実行
# ./quick_start.sh nohup              # Nohupで実行

set -e

# デフォルト設定
export MODEL_NAME=${MODEL_NAME:-llama3.1:70b}
export LIMIT_PAIRS=${LIMIT_PAIRS:-100}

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

echo "🚀 Llama評価 - クイックスタート"
echo "モデル: $MODEL_NAME"
echo "ペア数: $LIMIT_PAIRS"
echo "同時実行数: $MAX_CONCURRENT"
echo "GPU数: $GPU_COUNT"
echo ""

METHOD=${1:-screen}
DOCKER_CMD="MODEL_NAME=$MODEL_NAME MAX_CONCURRENT=$MAX_CONCURRENT OLLAMA_NUM_PARALLEL=$OLLAMA_NUM_PARALLEL LIMIT_PAIRS=$LIMIT_PAIRS docker-compose -f docker-compose-optimized.yml up --build"

case $METHOD in
    screen)
        if ! command -v screen &> /dev/null; then
            echo "❌ screenがインストールされていません: sudo apt-get install screen"
            exit 1
        fi
        SESSION="llama_$(date +%H%M%S)"
        screen -dmS "$SESSION" bash -c "$DOCKER_CMD; echo 'Press Enter to exit'; read"
        echo "✅ Screen セッション '$SESSION' を開始"
        echo "   接続: screen -r $SESSION"
        ;;
        
    tmux)
        if ! command -v tmux &> /dev/null; then
            echo "❌ tmuxがインストールされていません: sudo apt-get install tmux"
            exit 1
        fi
        SESSION="llama_$(date +%H%M%S)"
        tmux new-session -d -s "$SESSION" bash -c "$DOCKER_CMD"
        echo "✅ Tmux セッション '$SESSION' を開始"
        echo "   接続: tmux attach -t $SESSION"
        ;;
        
    nohup)
        LOG="docker_$(date +%Y%m%d_%H%M%S).log"
        nohup bash -c "$DOCKER_CMD" > "$LOG" 2>&1 &
        echo "✅ バックグラウンドで実行開始"
        echo "   ログ: tail -f $LOG"
        ;;
        
    *)
        echo "❌ 無効な方法: $METHOD"
        echo "   使用可能: screen, tmux, nohup"
        exit 1
        ;;
esac






