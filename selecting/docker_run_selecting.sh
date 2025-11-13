#!/bin/bash
# Selecting戦略用Docker実行スクリプト

set -e

echo "🦙 Selecting戦略評価Docker実行開始"
echo "実行時刻: $(date)"
echo "作業ディレクトリ: $(pwd)"
echo "ユーザー: $(whoami)"

# 環境変数の設定
export MAX_CONCURRENT=${MAX_CONCURRENT:-5}
export MODEL_BEFORE=${MODEL_BEFORE:-llama3.1:8b}
export MODEL_AFTER=${MODEL_AFTER:-llama3.1:70b}

# ファイルパスの設定（環境変数で上書き可能）
export CANDIDATES_JSON=${CANDIDATES_JSON:-results_wdc/run_1k_ite0_wdc/graphs/knn_graph_full_k10.json}
export GROUND_TRUTH_YAML=${GROUND_TRUTH_YAML:-benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml}
export DATA_TYPE=${DATA_TYPE:-wdc_product}

echo "環境設定:"
echo "  MAX_CONCURRENT: $MAX_CONCURRENT"
echo "  MODEL_BEFORE: $MODEL_BEFORE"
echo "  MODEL_AFTER: $MODEL_AFTER"
echo "  CANDIDATES_JSON: $CANDIDATES_JSON"
echo "  GROUND_TRUTH_YAML: $GROUND_TRUTH_YAML"
echo "  DATA_TYPE: $DATA_TYPE"

# 出力ディレクトリの作成
echo "📁 出力ディレクトリの準備..."
OUTPUT_BASE_DIR=$(dirname $(dirname "$CANDIDATES_JSON"))
mkdir -p "${OUTPUT_BASE_DIR}/evaluation_results"
mkdir -p /app/cache

# ディレクトリの権限確認
echo "📋 ディレクトリ権限確認:"
for dir in "${OUTPUT_BASE_DIR}/evaluation_results" "/app/cache"; do
    if [ -d "$dir" ]; then
        echo "  $dir: 存在=✅, 書き込み可能=$([ -w "$dir" ] && echo "✅" || echo "❌")"
    else
        echo "  $dir: 存在=❌"
    fi
done

# ファイル存在確認
echo "📋 入力ファイル確認:"
for file in "$GROUND_TRUTH_YAML" "$CANDIDATES_JSON"; do
    if [ -f "$file" ]; then
        size=$(stat -c%s "$file" 2>/dev/null || stat -f%z "$file" 2>/dev/null || echo "unknown")
        echo "  $file: 存在=✅, サイズ=${size} bytes"
    else
        echo "  $file: 存在=❌"
        echo "⚠️  警告: ファイルが見つかりません。実行を続行しますが、エラーになる可能性があります。"
    fi
done

# Ollamaサーバーの起動（バックグラウンド）
echo "🦙 Ollamaサーバー起動..."
ollama serve &
OLLAMA_PID=$!

# Ollamaサーバーの起動待機（10分に延長）
echo "⏳ Ollamaサーバーの起動を待機中（最大10分）..."
for i in {1..300}; do
    if curl -s http://localhost:11434/api/tags >/dev/null 2>&1; then
        echo "✅ Ollamaサーバーが起動しました"
        break
    fi
    echo "  待機中... ($i/300)"
    sleep 2
done

# Llamaモデルの確認/ダウンロード
echo "🔍 モデルの確認..."
echo "🤖 使用モデル: $MODEL_BEFORE, $MODEL_AFTER"

for MODEL in "$MODEL_BEFORE" "$MODEL_AFTER"; do
    if ! ollama list | grep -q "$MODEL"; then
        echo "📥 $MODEL モデルをダウンロード中..."
        ollama pull "$MODEL"
    else
        echo "✅ $MODEL モデルが利用可能です"
    fi
done

# 実行前のディレクトリ状態
echo "📋 実行前のディレクトリ状態:"
echo "結果ディレクトリ内容:"
ls -la "${OUTPUT_BASE_DIR}/evaluation_results/" 2>/dev/null || echo "  (ディレクトリが空または存在しません)"

# Selecting戦略評価スクリプトの実行
echo "🚀 Selecting戦略評価スクリプト実行開始..."

python3 evaluate_finetuning_performance_async_selecting.py \
    --candidates_json "$CANDIDATES_JSON" \
    --ground_truth_yaml "$GROUND_TRUTH_YAML" \
    --data_type "$DATA_TYPE" \
    --model_before_ft "$MODEL_BEFORE" \
    --model_after_ft "$MODEL_AFTER" \
    --ollama_url "http://localhost:11434" \
    --max_concurrent "$MAX_CONCURRENT"

SCRIPT_EXIT_CODE=$?

# 実行後のディレクトリ状態
echo "📋 実行後のディレクトリ状態:"
echo "結果ディレクトリ内容:"
ls -la "${OUTPUT_BASE_DIR}/evaluation_results/" 2>/dev/null || echo "  (ディレクトリが空または存在しません)"

# Ollamaサーバーの停止
echo "🛑 Ollamaサーバーを停止中..."
kill $OLLAMA_PID 2>/dev/null || true

echo "✅ Selecting戦略評価スクリプト実行完了"
echo "終了コード: $SCRIPT_EXIT_CODE"
echo "実行終了時刻: $(date)"

exit $SCRIPT_EXIT_CODE


































