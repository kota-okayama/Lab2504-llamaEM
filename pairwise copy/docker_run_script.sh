#!/bin/bash
# Docker内でのLlama実験実行スクリプト

set -e

echo "=== Docker内でのLlama実験開始 ==="
echo "開始時刻: $(date)"

# 設定
MODEL="llama3.1"
PAIRS_CSV="results_wdc/run_1k_wdc/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv"
GROUND_TRUTH_YAML="benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml"
LIMIT_PAIRS=${LIMIT_PAIRS:-100}  # 環境変数で上書き可能
MAX_CONCURRENT=${MAX_CONCURRENT:-3}

echo "設定:"
echo "  モデル: $MODEL"
echo "  制限ペア数: $LIMIT_PAIRS"
echo "  最大同時実行数: $MAX_CONCURRENT"

# Ollamaサーバーをバックグラウンドで起動
echo "Ollamaサーバーを起動中..."
ollama serve &
OLLAMA_PID=$!

# サーバーの起動を待機
echo "Ollamaサーバーの起動を待機中..."
for i in {1..30}; do
    if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
        echo "✓ Ollamaサーバーが起動しました"
        break
    fi
    if [ $i -eq 30 ]; then
        echo "✗ Ollamaサーバーの起動に失敗しました"
        exit 1
    fi
    sleep 2
done

# モデルのダウンロード
echo "モデル '$MODEL' をダウンロード中..."
if ! ollama list | grep -q "$MODEL"; then
    ollama pull "$MODEL"
    echo "✓ モデルのダウンロードが完了しました"
else
    echo "✓ モデルは既にダウンロード済みです"
fi

# 必要なファイルの存在確認
if [ ! -f "$PAIRS_CSV" ]; then
    echo "✗ 候補ペアファイルが見つかりません: $PAIRS_CSV"
    exit 1
fi

if [ ! -f "$GROUND_TRUTH_YAML" ]; then
    echo "✗ 正解データファイルが見つかりません: $GROUND_TRUTH_YAML"
    exit 1
fi

echo "✓ 必要なファイルが確認できました"

# 実験実行
echo "実験を開始します..."
python3 test_llama_evaluation_clean.py \
    --pairs_csv "$PAIRS_CSV" \
    --ground_truth_yaml "$GROUND_TRUTH_YAML" \
    --model "$MODEL" \
    --ollama_url "http://localhost:11434" \
    --max_concurrent "$MAX_CONCURRENT" \
    --limit_pairs "$LIMIT_PAIRS"

EXIT_CODE=$?

echo "終了時刻: $(date)"

if [ $EXIT_CODE -eq 0 ]; then
    echo "✓ 実験が正常に完了しました"
    
    # 結果ファイルの一覧表示
    echo ""
    echo "生成された結果ファイル:"
    find results_wdc/run_1k_wdc/evaluation_results/ -name "llama_eval_*" -type f 2>/dev/null | head -10
    
    # 結果のサマリー表示
    if [ -f llama_evaluation_cache.pkl ]; then
        echo "キャッシュファイルサイズ: $(du -h llama_evaluation_cache.pkl | cut -f1)"
    fi
else
    echo "✗ 実験が異常終了しました (終了コード: $EXIT_CODE)"
fi

# Ollamaサーバーを停止
if [ ! -z "$OLLAMA_PID" ]; then
    kill $OLLAMA_PID 2>/dev/null || true
fi

exit $EXIT_CODE
