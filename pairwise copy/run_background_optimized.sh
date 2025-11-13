#!/bin/bash
# バックグラウンド実行用最適化スクリプト
# WIFI切断後も実行を継続

set -e

echo "=== Llamaエンティティマッチング - バックグラウンド実行スクリプト ==="
echo "実行時刻: $(date)"
echo "作業ディレクトリ: $(pwd)"

# === システムスペックの自動検出 ===
CPU_CORES=$(nproc)
TOTAL_MEM_GB=$(free -g | awk '/^Mem:/{print $2}')
GPU_COUNT=$(nvidia-smi --list-gpus 2>/dev/null | wc -l || echo 0)

echo ""
echo "📊 システムスペック検出:"
echo "  CPU コア数: $CPU_CORES"
echo "  総メモリ: ${TOTAL_MEM_GB}GB"
echo "  GPU数: $GPU_COUNT"

# === 同時実行数の自動最適化 ===
# llama3.1:70b は大きなモデルなので、メモリと計算リソースを考慮
if [ $GPU_COUNT -ge 2 ]; then
    # デュアルGPU構成
    RECOMMENDED_CONCURRENT=$((CPU_CORES / 2))
    RECOMMENDED_PARALLEL=$((GPU_COUNT * 4))
    echo "  構成: デュアルGPU"
elif [ $GPU_COUNT -eq 1 ]; then
    # シングルGPU構成
    RECOMMENDED_CONCURRENT=$((CPU_CORES / 3))
    RECOMMENDED_PARALLEL=4
    echo "  構成: シングルGPU"
else
    # CPU のみ
    RECOMMENDED_CONCURRENT=$((CPU_CORES / 4))
    RECOMMENDED_PARALLEL=2
    echo "  構成: CPU のみ"
fi

# llama3.1:70b は大きいので、推奨値をさらに控えめに調整
RECOMMENDED_CONCURRENT=$((RECOMMENDED_CONCURRENT > 8 ? 8 : RECOMMENDED_CONCURRENT))
RECOMMENDED_CONCURRENT=$((RECOMMENDED_CONCURRENT < 2 ? 2 : RECOMMENDED_CONCURRENT))

echo ""
echo "🔧 推奨設定（llama3.1:70b用に最適化）:"
echo "  MAX_CONCURRENT: $RECOMMENDED_CONCURRENT （同時実行タスク数）"
echo "  OLLAMA_NUM_PARALLEL: $RECOMMENDED_PARALLEL （Ollama並列処理数）"
echo ""

# === 環境変数の設定 ===
# ユーザー指定値がある場合はそれを優先、なければ推奨値を使用
export MODEL_NAME=${MODEL_NAME:-llama3.1:70b}
export LIMIT_PAIRS=${LIMIT_PAIRS:-100}
export MAX_CONCURRENT=${MAX_CONCURRENT:-$RECOMMENDED_CONCURRENT}
export OLLAMA_NUM_PARALLEL=${OLLAMA_NUM_PARALLEL:-$RECOMMENDED_PARALLEL}

echo "📝 実行設定:"
echo "  モデル: $MODEL_NAME"
echo "  評価ペア数: $LIMIT_PAIRS"
echo "  同時実行数: $MAX_CONCURRENT"
echo "  Ollama並列処理数: $OLLAMA_NUM_PARALLEL"
echo ""

# === 実行方法の選択 ===
echo "🚀 実行方法を選択してください:"
echo "  1) screen セッションで実行（推奨）"
echo "  2) tmux セッションで実行"
echo "  3) nohup でバックグラウンド実行"
echo "  4) フォアグラウンドで実行（テスト用）"
echo ""

# 自動選択（デフォルトはscreen）
EXECUTION_METHOD=${EXECUTION_METHOD:-1}

if [ -t 0 ]; then
    # インタラクティブモード
    read -p "選択 (1-4) [デフォルト: 1]: " choice
    EXECUTION_METHOD=${choice:-1}
fi

# Docker Compose コマンド
DOCKER_CMD="MODEL_NAME=$MODEL_NAME MAX_CONCURRENT=$MAX_CONCURRENT OLLAMA_NUM_PARALLEL=$OLLAMA_NUM_PARALLEL LIMIT_PAIRS=$LIMIT_PAIRS docker-compose -f docker-compose-optimized.yml up --build"

case $EXECUTION_METHOD in
    1)
        echo "✅ screen セッションで実行します"
        # screenがインストールされているか確認
        if ! command -v screen &> /dev/null; then
            echo "❌ screenがインストールされていません"
            echo "   インストール: sudo apt-get install screen"
            exit 1
        fi
        
        SESSION_NAME="llama_eval_$(date +%Y%m%d_%H%M%S)"
        echo "📺 Screen セッション名: $SESSION_NAME"
        echo ""
        echo "💡 使い方:"
        echo "  - デタッチ（切断）: Ctrl+A, D"
        echo "  - 再接続: screen -r $SESSION_NAME"
        echo "  - セッション一覧: screen -ls"
        echo ""
        echo "3秒後に実行を開始します..."
        sleep 3
        
        screen -dmS "$SESSION_NAME" bash -c "$DOCKER_CMD; echo '実行完了。Enterキーで終了'; read"
        echo "✅ Screen セッション '$SESSION_NAME' を開始しました"
        echo "   再接続: screen -r $SESSION_NAME"
        ;;
        
    2)
        echo "✅ tmux セッションで実行します"
        # tmuxがインストールされているか確認
        if ! command -v tmux &> /dev/null; then
            echo "❌ tmuxがインストールされていません"
            echo "   インストール: sudo apt-get install tmux"
            exit 1
        fi
        
        SESSION_NAME="llama_eval_$(date +%Y%m%d_%H%M%S)"
        echo "📺 Tmux セッション名: $SESSION_NAME"
        echo ""
        echo "💡 使い方:"
        echo "  - デタッチ（切断）: Ctrl+B, D"
        echo "  - 再接続: tmux attach -t $SESSION_NAME"
        echo "  - セッション一覧: tmux ls"
        echo ""
        echo "3秒後に実行を開始します..."
        sleep 3
        
        tmux new-session -d -s "$SESSION_NAME" bash -c "$DOCKER_CMD"
        echo "✅ Tmux セッション '$SESSION_NAME' を開始しました"
        echo "   再接続: tmux attach -t $SESSION_NAME"
        ;;
        
    3)
        echo "✅ nohup でバックグラウンド実行します"
        LOG_FILE="docker_run_$(date +%Y%m%d_%H%M%S).log"
        echo "📝 ログファイル: $LOG_FILE"
        echo ""
        echo "💡 使い方:"
        echo "  - ログ確認: tail -f $LOG_FILE"
        echo "  - プロセス確認: ps aux | grep docker-compose"
        echo "  - 停止: docker-compose -f docker-compose-optimized.yml down"
        echo ""
        echo "3秒後に実行を開始します..."
        sleep 3
        
        nohup bash -c "$DOCKER_CMD" > "$LOG_FILE" 2>&1 &
        PID=$!
        echo "✅ バックグラウンドで実行を開始しました (PID: $PID)"
        echo "   ログファイル: $LOG_FILE"
        echo "   ログ確認: tail -f $LOG_FILE"
        ;;
        
    4)
        echo "✅ フォアグラウンドで実行します（テスト用）"
        echo "   注意: SSH切断すると実行が停止します"
        echo ""
        sleep 2
        eval "$DOCKER_CMD"
        ;;
        
    *)
        echo "❌ 無効な選択です"
        exit 1
        ;;
esac

echo ""
echo "=== 実行開始完了 ==="
echo "終了時刻: $(date)"






