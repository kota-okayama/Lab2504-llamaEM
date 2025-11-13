#!/bin/bash
# 全データセットを順番に実行するスクリプト（Tmux版）

set -e

echo "=========================================="
echo "  全データセット順次実行スクリプト"
echo "=========================================="
echo ""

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

# === 作業ディレクトリ ===
cd /home/okayama/server_transfer_package

# === Tmuxセッション名 ===
SESSION="llama_all_$(date +%m%d_%H%M%S)"

echo "🚀 Tmuxセッション '$SESSION' を開始します"
echo ""
echo "実行予定のデータセット:"
echo "  1. Bib Kyoto"
echo "  2. Music Leipzig"
echo "  3. Persons Leipzig"
echo "  4. Walmart-Amazon"
echo ""
echo "💡 Tmuxの使い方:"
echo "  デタッチ（切断）: Ctrl+B → D"
echo "  再接続: tmux attach -t $SESSION"
echo "  セッション一覧: tmux ls"
echo ""

# === 確認プロンプト ===
if [ -t 0 ]; then
    read -p "全データセットの順次実行を開始しますか？ (y/N): " confirm
    if [ "$confirm" != "y" ] && [ "$confirm" != "Y" ]; then
        echo "キャンセルしました"
        exit 0
    fi
    echo ""
fi

# === 実行スクリプトの作成 ===
cat > /tmp/run_all_datasets_script.sh << 'SCRIPT_EOF'
#!/bin/bash
set -e

cd /home/okayama/server_transfer_package

echo "=========================================="
echo "  全データセット順次実行開始"
echo "  開始時刻: $(date)"
echo "=========================================="
echo ""

# === 1. Bib Kyoto ===
echo "=========================================="
echo "  [1/4] Bib Kyoto 実行開始"
echo "  開始時刻: $(date)"
echo "=========================================="
echo ""

MODEL_NAME=llama3.1:8b \
PAIRS_CSV=results_bibkyoto/run_1k_ite0_kyoto/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv \
GROUND_TRUTH_YAML=benchmark/bib_kyoto_20241024/1k/record.yml \
OUTPUT_DIR=results_bibkyoto/run_1k_ite0_kyoto/evaluation_results \
MAX_CONCURRENT=8 \
OLLAMA_NUM_PARALLEL=6 \
docker-compose -f docker-compose-optimized.yml up --build

echo ""
echo "✅ [1/4] Bib Kyoto 完了"
echo "  完了時刻: $(date)"
echo ""
sleep 5

# === 2. Music Leipzig ===
echo "=========================================="
echo "  [2/4] Music Leipzig 実行開始"
echo "  開始時刻: $(date)"
echo "=========================================="
echo ""

MODEL_NAME=llama3.1:8b \
PAIRS_CSV=results_music/run_1k_ite0_music/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv \
GROUND_TRUTH_YAML=benchmark/music_lepizig_20241024/1k/record.yml \
OUTPUT_DIR=results_music/run_1k_ite0_music/evaluation_results \
MAX_CONCURRENT=8 \
OLLAMA_NUM_PARALLEL=6 \
docker-compose -f docker-compose-optimized.yml up --build

echo ""
echo "✅ [2/4] Music Leipzig 完了"
echo "  完了時刻: $(date)"
echo ""
sleep 5

# === 3. Persons Leipzig ===
echo "=========================================="
echo "  [3/4] Persons Leipzig 実行開始"
echo "  開始時刻: $(date)"
echo "=========================================="
echo ""

MODEL_NAME=llama3.1:8b \
PAIRS_CSV=results_person/run_1k_ite0_person/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv \
GROUND_TRUTH_YAML=benchmark/persons_lepizig_20241024/1k/record.yml \
OUTPUT_DIR=results_person/run_1k_ite0_person/evaluation_results \
MAX_CONCURRENT=8 \
OLLAMA_NUM_PARALLEL=6 \
docker-compose -f docker-compose-optimized.yml up --build

echo ""
echo "✅ [3/4] Persons Leipzig 完了"
echo "  完了時刻: $(date)"
echo ""
sleep 5

# === 4. Walmart-Amazon ===
echo "=========================================="
echo "  [4/4] Walmart-Amazon 実行開始"
echo "  開始時刻: $(date)"
echo "=========================================="
echo ""

MODEL_NAME=llama3.1:8b \
PAIRS_CSV=results_walmart-amazon/run_1k_ite0_walmart-amazon/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv \
GROUND_TRUTH_YAML=benchmark/product_walmart_amazon/1k/test_subset_1.yml \
OUTPUT_DIR=results_walmart-amazon/run_1k_ite0_walmart-amazon/evaluation_results \
MAX_CONCURRENT=8 \
OLLAMA_NUM_PARALLEL=6 \
docker-compose -f docker-compose-optimized.yml up --build

echo ""
echo "✅ [4/4] Walmart-Amazon 完了"
echo "  完了時刻: $(date)"
echo ""

# === 完了メッセージ ===
echo ""
echo "=========================================="
echo "  🎉 全データセット実行完了！"
echo "  完了時刻: $(date)"
echo "=========================================="
echo ""
echo "結果確認:"
echo "  1. Bib Kyoto: results_bibkyoto/run_1k_ite0_kyoto/evaluation_results/"
echo "  2. Music Leipzig: results_music/run_1k_ite0_music/evaluation_results/"
echo "  3. Persons Leipzig: results_person/run_1k_ite0_person/evaluation_results/"
echo "  4. Walmart-Amazon: results_walmart-amazon/run_1k_ite0_walmart-amazon/evaluation_results/"
echo ""

# Tmuxセッションを維持（自動終了しない）
echo "このTmuxセッションは維持されます。"
echo "終了するには: exit または Ctrl+D"
bash
SCRIPT_EOF

chmod +x /tmp/run_all_datasets_script.sh

# === Tmuxセッション開始 ===
echo "🚀 Tmuxセッション '$SESSION' を開始します..."
sleep 2

tmux new-session -d -s "$SESSION" bash /tmp/run_all_datasets_script.sh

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
echo "5️⃣  セッション一覧確認:"
echo "   tmux ls"
echo ""
echo "6️⃣  緊急停止が必要な場合:"
echo "   docker-compose -f docker-compose-optimized.yml down"
echo ""
echo "=========================================="
echo ""
echo "🎉 バックグラウンドで実行中！"
echo "   WIFI切断してもOKです。"
echo ""




































