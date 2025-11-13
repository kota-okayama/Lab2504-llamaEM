#!/bin/bash
# Docker対応版実行スクリプト

set -e

echo "🐳 Docker対応版Llama評価スクリプト開始"
echo "実行時刻: $(date)"
echo "作業ディレクトリ: $(pwd)"
echo "ユーザー: $(whoami)"

# 環境変数の設定
export LIMIT_PAIRS=${LIMIT_PAIRS:-1}
export MAX_CONCURRENT=${MAX_CONCURRENT:-3}

echo "環境設定:"
echo "  LIMIT_PAIRS: $LIMIT_PAIRS"
echo "  MAX_CONCURRENT: $MAX_CONCURRENT"

# 出力ディレクトリの作成
echo "📁 出力ディレクトリの準備..."
mkdir -p /app/results_wdc/run_1k_wdc/evaluation_results
mkdir -p /app/results
mkdir -p /app/host_output/results
mkdir -p /app/cache

# ディレクトリの権限確認
echo "📋 ディレクトリ権限確認:"
for dir in "/app/results_wdc/run_1k_wdc/evaluation_results" "/app/results" "/app/host_output/results" "/app/cache"; do
    if [ -d "$dir" ]; then
        echo "  $dir: 存在=✅, 書き込み可能=$([ -w "$dir" ] && echo "✅" || echo "❌")"
    else
        echo "  $dir: 存在=❌"
    fi
done

# ファイル存在確認
echo "📋 入力ファイル確認:"
YAML_FILE="benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml"
CSV_FILE="results_wdc/run_1k_wdc/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv"

for file in "$YAML_FILE" "$CSV_FILE"; do
    if [ -f "$file" ]; then
        size=$(stat -c%s "$file" 2>/dev/null || stat -f%z "$file" 2>/dev/null || echo "unknown")
        echo "  $file: 存在=✅, サイズ=${size} bytes"
    else
        echo "  $file: 存在=❌"
    fi
done

# Ollamaサーバーの起動（バックグラウンド）
echo "🦙 Ollamaサーバー起動..."
ollama serve &
OLLAMA_PID=$!

# Ollamaサーバーの起動待機
echo "⏳ Ollamaサーバーの起動を待機中..."
for i in {1..30}; do
    if curl -s http://localhost:11434/api/tags >/dev/null 2>&1; then
        echo "✅ Ollamaサーバーが起動しました"
        break
    fi
    echo "  待機中... ($i/30)"
    sleep 2
done

# Llamaモデルの確認/ダウンロード
echo "🔍 Llamaモデルの確認..."
if ! ollama list | grep -q "llama3.1"; then
    echo "📥 Llama3.1モデルをダウンロード中..."
    ollama pull llama3.1
else
    echo "✅ Llama3.1モデルが利用可能です"
fi

# 実行前のディレクトリ状態
echo "📋 実行前のディレクトリ状態:"
echo "結果ディレクトリ内容:"
ls -la /app/results_wdc/run_1k_wdc/evaluation_results/ 2>/dev/null || echo "  (ディレクトリが空または存在しません)"

# Docker対応版スクリプトの実行
echo "🚀 Docker対応版評価スクリプト実行開始..."

python3 test_llama_docker_fixed.py \
    --pairs_csv "$CSV_FILE" \
    --ground_truth_yaml "$YAML_FILE" \
    --model "llama3.1" \
    --limit_pairs "$LIMIT_PAIRS"

SCRIPT_EXIT_CODE=$?

# 実行後のディレクトリ状態
echo "📋 実行後のディレクトリ状態:"
echo "結果ディレクトリ内容:"
ls -la /app/results_wdc/run_1k_wdc/evaluation_results/ 2>/dev/null || echo "  (ディレクトリが空または存在しません)"

echo "ホスト出力ディレクトリ内容:"
ls -la /app/host_output/results/ 2>/dev/null || echo "  (ディレクトリが空または存在しません)"

echo "追加結果ディレクトリ内容:"
ls -la /app/results/ 2>/dev/null || echo "  (ディレクトリが空または存在しません)"

# ファイルのコピー（フォールバック）
echo "📋 結果ファイルのコピー試行..."
for src_dir in "/app/results_wdc/run_1k_wdc/evaluation_results" "/tmp"; do
    if [ -d "$src_dir" ]; then
        for file in "$src_dir"/docker_llama_eval_*; do
            if [ -f "$file" ]; then
                echo "  コピー: $file -> /app/host_output/results/"
                cp "$file" /app/host_output/results/ 2>/dev/null || echo "    コピー失敗"
            fi
        done
    fi
done

# Ollamaサーバーの停止
echo "🛑 Ollamaサーバーを停止中..."
kill $OLLAMA_PID 2>/dev/null || true

echo "✅ Docker対応版スクリプト実行完了"
echo "終了コード: $SCRIPT_EXIT_CODE"
echo "実行終了時刻: $(date)"

exit $SCRIPT_EXIT_CODE
