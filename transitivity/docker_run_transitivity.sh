#!/bin/bash
# 推移律検証用Docker実行スクリプト

set -e

echo "🦙 推移律検証Docker実行開始"
echo "実行時刻: $(date)"
echo "作業ディレクトリ: $(pwd)"
echo "ユーザー: $(whoami)"

# 環境変数の設定
export MAX_CONCURRENT=${MAX_CONCURRENT:-5}
export MODEL=${MODEL:-llama3.1:8b}

# ファイルパスの設定（環境変数で上書き可能）
export CANDIDATES_JSON=${CANDIDATES_JSON:-results_wdc/run_1k_ite0_wdc/graphs/knn_graph_full_k10.json}
export GROUND_TRUTH_YAML=${GROUND_TRUTH_YAML:-benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml}
export DATA_TYPE=${DATA_TYPE:-wdc_product}

echo "環境設定:"
echo "  MAX_CONCURRENT: $MAX_CONCURRENT"
echo "  MODEL: $MODEL"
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
echo "🤖 使用モデル: $MODEL"

if ! ollama list | grep -q "$MODEL"; then
    echo "📥 $MODEL モデルをダウンロード中..."
    ollama pull "$MODEL"
else
    echo "✅ $MODEL モデルが利用可能です"
fi

# 実行前のディレクトリ状態
echo "📋 実行前のディレクトリ状態:"
echo "結果ディレクトリ内容:"
ls -la "${OUTPUT_BASE_DIR}/evaluation_results/" 2>/dev/null || echo "  (ディレクトリが空または存在しません)"

# 推移律検証評価スクリプトの実行
echo "🚀 推移律検証評価スクリプト実行開始..."

python3 evaluate_selecting_with_transitivity.py \
    --candidates_json "$CANDIDATES_JSON" \
    --ground_truth_yaml "$GROUND_TRUTH_YAML" \
    --data_type "$DATA_TYPE" \
    --model "$MODEL" \
    --ollama_url "http://localhost:11434" \
    --max_concurrent "$MAX_CONCURRENT"

SCRIPT_EXIT_CODE=$?

# 実行後のディレクトリ状態
echo "📋 実行後のディレクトリ状態:"
echo "結果ディレクトリ内容:"
ls -la "${OUTPUT_BASE_DIR}/evaluation_results/" 2>/dev/null || echo "  (ディレクトリが空または存在しません)"

# 結果ファイルを探して分析
if [ $SCRIPT_EXIT_CODE -eq 0 ]; then
    echo ""
    echo "📊 結果ファイルを探しています..."
    LATEST_RESULT=$(ls -t "${OUTPUT_BASE_DIR}/evaluation_results"/transitivity_eval_*.jsonl 2>/dev/null | head -1)
    
    if [ -n "$LATEST_RESULT" ]; then
        echo "✅ 結果ファイル: $LATEST_RESULT"
        echo ""
        echo "📈 分析を実行中..."
        python3 analyze_transitivity_results.py "$LATEST_RESULT" --save_violations || true
    else
        echo "⚠️  結果ファイルが見つかりませんでした"
    fi
fi

# Ollamaサーバーの停止
echo "🛑 Ollamaサーバーを停止中..."
kill $OLLAMA_PID 2>/dev/null || true

echo "✅ 推移律検証評価スクリプト実行完了"
echo "終了コード: $SCRIPT_EXIT_CODE"
echo "実行終了時刻: $(date)"

exit $SCRIPT_EXIT_CODE
































