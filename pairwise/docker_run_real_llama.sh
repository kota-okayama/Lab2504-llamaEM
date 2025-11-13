#!/bin/bash
# 実際のLlama評価用Docker実行スクリプト

set -e

echo "🦙 実際のLlama評価Docker実行開始"
echo "実行時刻: $(date)"
echo "作業ディレクトリ: $(pwd)"
echo "ユーザー: $(whoami)"

# 環境変数の設定（LIMIT_PAIRSが指定されていない場合は全ペア実行）
export LIMIT_PAIRS=${LIMIT_PAIRS}
export MAX_CONCURRENT=${MAX_CONCURRENT:-8}

# ファイルパスの設定（環境変数で上書き可能）
export PAIRS_CSV=${PAIRS_CSV:-results_wdc/run_1k_wdc/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv}
export GROUND_TRUTH_YAML=${GROUND_TRUTH_YAML:-benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml}
export OUTPUT_DIR=${OUTPUT_DIR:-/app/results_wdc/run_1k_wdc/evaluation_results}

echo "環境設定:"
echo "  LIMIT_PAIRS: ${LIMIT_PAIRS:-（制限なし）}"
echo "  MAX_CONCURRENT: $MAX_CONCURRENT"
echo "  PAIRS_CSV: $PAIRS_CSV"
echo "  GROUND_TRUTH_YAML: $GROUND_TRUTH_YAML"
echo "  OUTPUT_DIR: $OUTPUT_DIR"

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

# ファイル存在確認（環境変数から取得）
echo "📋 入力ファイル確認:"
YAML_FILE="$GROUND_TRUTH_YAML"
CSV_FILE="$PAIRS_CSV"

for file in "$YAML_FILE" "$CSV_FILE"; do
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
MODEL_NAME=${MODEL_NAME:-"llama3.1"}
echo "🤖 使用モデル: $MODEL_NAME"
if ! ollama list | grep -q "$MODEL_NAME"; then
    echo "📥 $MODEL_NAME モデルをダウンロード中..."
    ollama pull "$MODEL_NAME"
else
    echo "✅ $MODEL_NAME モデルが利用可能です"
fi

# 実行前のディレクトリ状態
echo "📋 実行前のディレクトリ状態:"
echo "結果ディレクトリ内容:"
ls -la /app/results_wdc/run_1k_wdc/evaluation_results/ 2>/dev/null || echo "  (ディレクトリが空または存在しません)"

# 実際のLlama評価スクリプトの実行
echo "🚀 実際のLlama評価スクリプト実行開始..."

# LIMIT_PAIRSが設定されている場合のみ引数に追加
if [ -n "$LIMIT_PAIRS" ]; then
    echo "評価ペア数制限: $LIMIT_PAIRS"
    python3 test_llama_evaluation_clean.py \
        --pairs_csv "$CSV_FILE" \
        --ground_truth_yaml "$YAML_FILE" \
        --model "$MODEL_NAME" \
        --limit_pairs "$LIMIT_PAIRS" \
        --max_concurrent "$MAX_CONCURRENT" \
        --ollama_url "http://localhost:11434" \
        --output_dir "$OUTPUT_DIR"
else
    echo "評価ペア数制限: なし（全ペア実行）"
    python3 test_llama_evaluation_clean.py \
        --pairs_csv "$CSV_FILE" \
        --ground_truth_yaml "$YAML_FILE" \
        --model "$MODEL_NAME" \
        --max_concurrent "$MAX_CONCURRENT" \
        --ollama_url "http://localhost:11434" \
        --output_dir "$OUTPUT_DIR"
fi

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
        for file in "$src_dir"/llama_eval_*; do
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

echo "✅ 実際のLlama評価スクリプト実行完了"
echo "終了コード: $SCRIPT_EXIT_CODE"
echo "実行終了時刻: $(date)"

exit $SCRIPT_EXIT_CODE
