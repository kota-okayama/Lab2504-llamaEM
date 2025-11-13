#!/bin/bash
set -e

echo "===== Query Optimizer for Entity Matching ====="
echo "Model: ${MODEL}"
echo "Data Type: ${DATA_TYPE}"
echo "Max Concurrent: ${MAX_CONCURRENT}"
echo ""

# Ollamaサーバーをバックグラウンドで起動
echo "Starting Ollama server..."
ollama serve &
OLLAMA_PID=$!

# Ollamaサーバーの起動を待機
sleep 5

# モデルをプルまたはロード
echo "Loading model: ${MODEL}..."
ollama pull ${MODEL} || echo "Model already exists or pull failed. Continuing..."

# モデルが利用可能か確認
ollama list

echo ""
echo "===== Starting Query Optimizer ====="
echo ""

# クエリオプティマイザーを実行
python3 query_optimizer.py \
  --selecting-results "${SELECTING_RESULTS}" \
  --knn-graph "${KNN_GRAPH}" \
  --ground-truth-yaml "${GROUND_TRUTH_YAML}" \
  --data-type "${DATA_TYPE}" \
  --model "${MODEL}" \
  --ollama-url http://localhost:11434 \
  --output-dir optimization_results \
  --max-concurrent "${MAX_CONCURRENT}" \
  ${MAX_CORRECTIONS:+--max-corrections ${MAX_CORRECTIONS}}

echo ""
echo "===== Query Optimizer Completed ====="

# Ollamaサーバーを停止
kill $OLLAMA_PID 2>/dev/null || true

# 結果を確認
if [ -d "optimization_results" ]; then
    echo ""
    echo "Results saved in optimization_results directory:"
    ls -lh optimization_results/
fi


















