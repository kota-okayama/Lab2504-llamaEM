#!/bin/bash
# Selecting戦略のセットアップをテストするスクリプト

set -e

echo "=========================================="
echo "  Selecting戦略セットアップテスト"
echo "=========================================="
echo ""

cd /home/okayama/server_transfer_package

# 1. ファイル存在確認
echo "📋 1. 必要なファイルの確認..."
FILES=(
    "evaluate_finetuning_performance_async_selecting.py"
    "Dockerfile.selecting"
    "docker-compose-selecting.yml"
    "docker_run_selecting.sh"
    "run_all_datasets_selecting.sh"
    "run_single_dataset_selecting.sh"
    "SELECTING_STRATEGY_GUIDE.md"
)

for file in "${FILES[@]}"; do
    if [ -f "$file" ]; then
        echo "  ✅ $file"
    else
        echo "  ❌ $file (見つかりません)"
    fi
done
echo ""

# 2. 実行権限確認
echo "📋 2. 実行権限の確認..."
EXEC_FILES=(
    "docker_run_selecting.sh"
    "run_all_datasets_selecting.sh"
    "run_single_dataset_selecting.sh"
)

for file in "${EXEC_FILES[@]}"; do
    if [ -x "$file" ]; then
        echo "  ✅ $file (実行可能)"
    else
        echo "  ❌ $file (実行権限なし)"
    fi
done
echo ""

# 3. データセットファイル確認
echo "📋 3. データセットファイルの確認..."
DATASETS=(
    "results_bibkyoto/run_1k_ite0_kyoto/graphs/knn_graph_full_k10.json|benchmark/bib_kyoto_20241024/1k/record.yml"
    "results_music/run_1k_ite0_music/graphs/knn_graph_full_k10.json|benchmark/music_lepizig_20241024/1k/record.yml"
    "results_person/run_1k_ite0_person/graphs/knn_graph_full_k10.json|benchmark/persons_lepizig_20241024/1k/record.yml"
    "results_walmart-amazon/run_1k_ite0_walmart-amazon/graphs/knn_graph_full_k10.json|benchmark/product_walmart_amazon/1k/test_subset_1.yml"
    "results_wdc/run_1k_ite0_wdc/graphs/knn_graph_full_k10.json|benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml"
)

DATASET_NAMES=("Bib Kyoto" "Music Leipzig" "Persons Leipzig" "Walmart-Amazon" "WDC")

for i in "${!DATASETS[@]}"; do
    IFS='|' read -r json_file yaml_file <<< "${DATASETS[$i]}"
    echo "  ${DATASET_NAMES[$i]}:"
    
    if [ -f "$json_file" ]; then
        echo "    ✅ KNN Graph: $json_file"
    else
        echo "    ❌ KNN Graph: $json_file (見つかりません)"
    fi
    
    if [ -f "$yaml_file" ]; then
        echo "    ✅ Ground Truth: $yaml_file"
    else
        echo "    ❌ Ground Truth: $yaml_file (見つかりません)"
    fi
done
echo ""

# 4. Pythonパッケージ確認
echo "📋 4. Pythonパッケージの確認..."
PACKAGES=("aiohttp" "asyncio" "yaml" "sklearn" "networkx" "tqdm" "pandas")

for package in "${PACKAGES[@]}"; do
    if python3 -c "import $package" 2>/dev/null; then
        echo "  ✅ $package"
    else
        echo "  ❌ $package (インストールされていません)"
    fi
done
echo ""

# 5. Ollama確認
echo "📋 5. Ollama の確認..."
if command -v ollama &> /dev/null; then
    echo "  ✅ Ollama がインストールされています"
    echo "  バージョン: $(ollama --version 2>/dev/null || echo '不明')"
    
    # Ollamaサーバーの状態確認
    if curl -s http://localhost:11434/api/tags >/dev/null 2>&1; then
        echo "  ✅ Ollamaサーバーが起動しています"
        echo "  利用可能なモデル:"
        ollama list | tail -n +2 | awk '{print "    - " $1}'
    else
        echo "  ⚠️  Ollamaサーバーが起動していません"
        echo "     起動コマンド: ollama serve &"
    fi
else
    echo "  ❌ Ollama がインストールされていません"
fi
echo ""

# 6. Docker確認
echo "📋 6. Docker の確認..."
if command -v docker &> /dev/null; then
    echo "  ✅ Docker がインストールされています"
    echo "  バージョン: $(docker --version)"
    
    if command -v docker-compose &> /dev/null; then
        echo "  ✅ Docker Compose がインストールされています"
        echo "  バージョン: $(docker-compose --version)"
    else
        echo "  ❌ Docker Compose がインストールされていません"
    fi
else
    echo "  ❌ Docker がインストールされていません"
fi
echo ""

# 7. 出力ディレクトリ確認
echo "📋 7. 出力ディレクトリの確認..."
OUTPUT_DIRS=(
    "results_bibkyoto/run_1k_ite0_kyoto/evaluation_results"
    "results_music/run_1k_ite0_music/evaluation_results"
    "results_person/run_1k_ite0_person/evaluation_results"
    "results_walmart-amazon/run_1k_ite0_walmart-amazon/evaluation_results"
    "results_wdc/run_1k_ite0_wdc/evaluation_results"
)

for dir in "${OUTPUT_DIRS[@]}"; do
    if [ -d "$dir" ]; then
        if [ -w "$dir" ]; then
            echo "  ✅ $dir (書き込み可能)"
        else
            echo "  ⚠️  $dir (書き込み権限なし)"
        fi
    else
        echo "  ℹ️  $dir (存在しません - 自動作成されます)"
    fi
done
echo ""

# まとめ
echo "=========================================="
echo "  セットアップテスト完了"
echo "=========================================="
echo ""
echo "次のステップ:"
echo "  1. 不足しているパッケージをインストール:"
echo "     pip install aiohttp pyyaml scikit-learn networkx tqdm pandas"
echo ""
echo "  2. Ollamaサーバーを起動（まだの場合）:"
echo "     ollama serve &"
echo ""
echo "  3. 必要なモデルをダウンロード:"
echo "     ollama pull llama3.1:8b"
echo "     ollama pull llama3.1:70b"
echo ""
echo "  4. テスト実行（単一データセット）:"
echo "     ./run_single_dataset_selecting.sh wdc"
echo ""
echo "  5. 全データセット実行:"
echo "     tmux new -s selecting_eval"
echo "     ./run_all_datasets_selecting.sh"
echo ""


































