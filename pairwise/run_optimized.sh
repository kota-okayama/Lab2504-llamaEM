#!/bin/bash
# 最適化設定で全ペア実行（デュアル RTX 3090用）

set -e

echo "🚀 Llama評価 - 最適化設定で実行"
echo ""
echo "📊 システム構成:"
echo "  GPU: デュアル RTX 3090 (24GB × 2)"
echo "  CPU: 24コア"
echo ""
echo "⚙️  最適化設定:"
echo "  MODEL_NAME: llama3.1:70b"
echo "  MAX_CONCURRENT: 8（8タスク同時実行）"
echo "  OLLAMA_NUM_PARALLEL: 6（Ollama並列処理）"
echo ""
echo "📈 予測:"
echo "  総ペア数: 約6,145ペア"
echo "  推定実行時間: 約3-4時間"
echo "  GPU使用率: 80-90%"
echo ""

# 設定
export MODEL_NAME=llama3.1:70b
export MAX_CONCURRENT=8
export OLLAMA_NUM_PARALLEL=6

# Tmux確認
if ! command -v tmux &> /dev/null; then
    echo "❌ tmuxがインストールされていません"
    echo "   インストール: sudo apt-get install tmux"
    exit 1
fi

SESSION="llama_opt_$(date +%m%d_%H%M)"
DOCKER_CMD="MODEL_NAME=$MODEL_NAME MAX_CONCURRENT=$MAX_CONCURRENT OLLAMA_NUM_PARALLEL=$OLLAMA_NUM_PARALLEL docker-compose -f docker-compose-optimized.yml up --build"

echo "💡 Tmuxの使い方:"
echo "  デタッチ（切断）: Ctrl+B → D"
echo "  再接続: tmux attach -t $SESSION"
echo "  セッション一覧: tmux ls"
echo ""
echo "📝 監視コマンド:"
echo "  GPU使用率: watch -n 1 nvidia-smi"
echo "  ログ確認: docker logs -f llama-entity-matching-optimized"
echo ""

# 確認プロンプト
if [ -t 0 ]; then
    read -p "最適化設定で実行を開始しますか？ (y/N): " confirm
    if [ "$confirm" != "y" ] && [ "$confirm" != "Y" ]; then
        echo "キャンセルしました"
        exit 0
    fi
fi

echo ""
echo "3秒後にTmuxセッション '$SESSION' を開始します..."
sleep 3

tmux new-session -d -s "$SESSION" bash -c "$DOCKER_CMD"

echo ""
echo "✅ Tmuxセッション '$SESSION' を開始しました！"
echo ""
echo "📝 次のステップ:"
echo "  1. セッションに接続して確認:"
echo "     tmux attach -t $SESSION"
echo ""
echo "  2. デタッチしてバックグラウンド化:"
echo "     Ctrl+B を押してから D を押す"
echo ""
echo "  3. 別のターミナルでGPU監視（オプション）:"
echo "     watch -n 1 nvidia-smi"
echo ""
echo "  4. 数時間後に結果確認:"
echo "     ls -lh results/"
echo "     cat results/llama_eval_*_report.txt"
echo ""
echo "🎉 実行開始完了！"



