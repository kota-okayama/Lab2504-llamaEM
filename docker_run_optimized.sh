#!/bin/bash
# 高性能マシン用最適化Docker実行スクリプト
# Ryzen 9 5900X + 64GB RAM + デュアルRTX 3090 対応

set -e

echo "🚀 高性能マシン用Llama評価Docker実行開始"
echo "実行時刻: $(date)"
echo "作業ディレクトリ: $(pwd)"
echo "ユーザー: $(whoami)"

# === 高性能環境変数の設定 ===
export LIMIT_PAIRS=${LIMIT_PAIRS:-5}          # デフォルト5ペア（テスト用）
export MAX_CONCURRENT=${MAX_CONCURRENT:-4}     # テスト用に少なめ
export OUTPUT_DIR=${OUTPUT_DIR:-/app/results_wdc/run_1k_wdc/evaluation_results}

# GPU設定
export CUDA_VISIBLE_DEVICES=0,1
export NVIDIA_VISIBLE_DEVICES=all

# CPU最適化設定
export OMP_NUM_THREADS=12
export OMP_THREAD_LIMIT=24
export OMP_PROC_BIND=true
export OMP_PLACES=cores

# PyTorch最適化
export PYTORCH_CUDA_ALLOC_CONF=max_split_size_mb:512
export TOKENIZERS_PARALLELISM=true

# 日本時間設定
export TZ=Asia/Tokyo

echo "🔧 高性能環境設定:"
echo "  LIMIT_PAIRS: $LIMIT_PAIRS"
echo "  MAX_CONCURRENT: $MAX_CONCURRENT"
echo "  OUTPUT_DIR: $OUTPUT_DIR"
echo "  CUDA_VISIBLE_DEVICES: $CUDA_VISIBLE_DEVICES"
echo "  OMP_NUM_THREADS: $OMP_NUM_THREADS"

# システム情報表示
echo "💻 システム情報:"
echo "  CPU情報: $(nproc) コア利用可能"
echo "  メモリ情報: $(free -h | grep '^Mem:' | awk '{print $2}') 総メモリ"
if command -v nvidia-smi &> /dev/null; then
    echo "  GPU情報:"
    nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits | nl -v0 -s': GPU'
fi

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
echo "🦙 Ollamaサーバー起動（GPU対応）..."
# GPU使用を明示的に有効化
OLLAMA_GPU=1 ollama serve &
OLLAMA_PID=$!

# Ollamaサーバーの起動待機
echo "⏳ Ollamaサーバーの起動を待機中..."
for i in {1..60}; do  # 待機時間を延長（GPU初期化のため）
    if curl -s http://localhost:11434/api/tags >/dev/null 2>&1; then
        echo "✅ Ollamaサーバーが起動しました"
        break
    fi
    if [ $i -eq 60 ]; then
        echo "❌ Ollamaサーバーの起動に失敗しました"
        exit 1
    fi
    echo "  待機中... ($i/60)"
    sleep 2
done

# GPU使用状況確認
if command -v nvidia-smi &> /dev/null; then
    echo "🔍 GPU使用状況確認:"
    nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv,noheader,nounits | nl -v0 -s': GPU'
fi

# Llamaモデルの確認/ダウンロード
echo "🔍 Llamaモデルの確認..."
MODEL_NAME=${MODEL_NAME:-"llama3.1"}
echo "🤖 使用モデル: $MODEL_NAME"
if ! ollama list | grep -q "$MODEL_NAME"; then
    echo "📥 $MODEL_NAME モデルをダウンロード中（GPU対応）..."
    ollama pull "$MODEL_NAME"
else
    echo "✅ $MODEL_NAME モデルが利用可能です"
fi

# モデルの事前読み込み（パフォーマンス向上）
echo "🔄 モデルの事前読み込み..."
curl -s -X POST http://localhost:11434/api/generate \
    -H "Content-Type: application/json" \
    -d "{\"model\":\"$MODEL_NAME\",\"prompt\":\"test\",\"stream\":false}" > /dev/null || true

# 実行前のディレクトリ状態
echo "📋 実行前のディレクトリ状態:"
echo "結果ディレクトリ内容:"
ls -la /app/results_wdc/run_1k_wdc/evaluation_results/ 2>/dev/null || echo "  (ディレクトリが空または存在しません)"

# 実際のLlama評価スクリプトの実行
echo "🚀 高性能Llama評価スクリプト実行開始..."
echo "開始時刻: $(date)"

# プロセス優先度を上げる（高性能マシンなので）
nice -n -10 python3 test_llama_evaluation_clean.py \
    --pairs_csv "$CSV_FILE" \
    --ground_truth_yaml "$YAML_FILE" \
    --model "$MODEL_NAME" \
    --limit_pairs "$LIMIT_PAIRS" \
    --max_concurrent "$MAX_CONCURRENT" \
    --ollama_url "http://localhost:11434" \
    --output_dir "$OUTPUT_DIR"

SCRIPT_EXIT_CODE=$?

echo "終了時刻: $(date)"

# 実行後のGPU使用状況確認
if command -v nvidia-smi &> /dev/null; then
    echo "📊 実行後GPU使用状況:"
    nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv,noheader,nounits | nl -v0 -s': GPU'
fi

# 実行後のディレクトリ状態
echo "📋 実行後のディレクトリ状態:"
echo "結果ディレクトリ内容:"
ls -la /app/results_wdc/run_1k_wdc/evaluation_results/ 2>/dev/null || echo "  (ディレクトリが空または存在しません)"

echo "ホスト出力ディレクトリ内容:"
ls -la /app/host_output/results/ 2>/dev/null || echo "  (ディレクトリが空または存在しません)"

# パフォーマンス統計表示
if [ -f llama_evaluation_cache.pkl ]; then
    cache_size=$(du -h llama_evaluation_cache.pkl | cut -f1)
    echo "📊 キャッシュファイルサイズ: $cache_size"
fi

# 結果ファイルのコピー（フォールバック）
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

# 最終GPU状態確認
if command -v nvidia-smi &> /dev/null; then
    echo "🔍 最終GPU状態:"
    nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits | nl -v0 -s': GPU'
fi

echo "✅ 高性能Llama評価スクリプト実行完了"
echo "終了コード: $SCRIPT_EXIT_CODE"
echo "実行終了時刻: $(date)"

exit $SCRIPT_EXIT_CODE
