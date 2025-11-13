#!/bin/bash
# 推移律検証のテスト実行スクリプト

set -e

cd /home/okayama/server_transfer_package

echo "=========================================="
echo "  推移律検証テスト実行"
echo "  開始時刻: $(date)"
echo "=========================================="
echo ""

# データセット選択（デフォルト: WDC）
DATASET=${1:-wdc}

case $DATASET in
  bib|bibkyoto)
    echo "📚 Bib Kyoto データセット"
    CANDIDATES_JSON=results_bibkyoto/run_1k_ite0_kyoto/graphs/knn_graph_full_k10.json
    GROUND_TRUTH_YAML=benchmark/bib_kyoto_20241024/1k/record.yml
    DATA_TYPE=bib
    ;;
    
  music)
    echo "🎵 Music Leipzig データセット"
    CANDIDATES_JSON=results_music/run_1k_ite0_music/graphs/knn_graph_full_k10.json
    GROUND_TRUTH_YAML=benchmark/music_lepizig_20241024/1k/record.yml
    DATA_TYPE=music
    ;;
    
  person|persons)
    echo "👤 Persons Leipzig データセット"
    CANDIDATES_JSON=results_person/run_1k_ite0_person/graphs/knn_graph_full_k10.json
    GROUND_TRUTH_YAML=benchmark/persons_lepizig_20241024/1k/record.yml
    DATA_TYPE=person
    ;;
    
  walmart|walmart-amazon)
    echo "🛒 Walmart-Amazon データセット"
    CANDIDATES_JSON=results_walmart-amazon/run_1k_ite0_walmart-amazon/graphs/knn_graph_full_k10.json
    GROUND_TRUTH_YAML=benchmark/product_walmart_amazon/1k/test_subset_1.yml
    DATA_TYPE=walmart_amazon_product
    ;;
    
  wdc)
    echo "🏪 WDC データセット"
    CANDIDATES_JSON=results_wdc/run_1k_ite0_wdc/graphs/knn_graph_full_k10.json
    GROUND_TRUTH_YAML=benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml
    DATA_TYPE=wdc_product
    ;;
    
  *)
    echo "❌ エラー: 不明なデータセット '$DATASET'"
    echo ""
    echo "使用可能なデータセット:"
    echo "  - bib (bibkyoto)"
    echo "  - music"
    echo "  - person (persons)"
    echo "  - walmart (walmart-amazon)"
    echo "  - wdc"
    echo ""
    echo "使用例: ./run_transitivity_test.sh wdc"
    exit 1
    ;;
esac

# モデル設定
MODEL=${MODEL:-llama3.1:8b}
OLLAMA_URL=${OLLAMA_URL:-http://localhost:11434}
MAX_CONCURRENT=${MAX_CONCURRENT:-5}

echo "設定:"
echo "  モデル: $MODEL"
echo "  Ollama URL: $OLLAMA_URL"
echo "  最大同時実行数: $MAX_CONCURRENT"
echo "  候補JSON: $CANDIDATES_JSON"
echo "  正解YAML: $GROUND_TRUTH_YAML"
echo "  データタイプ: $DATA_TYPE"
echo ""

# ファイル存在確認
if [ ! -f "$CANDIDATES_JSON" ]; then
    echo "❌ エラー: 候補JSONファイルが見つかりません: $CANDIDATES_JSON"
    exit 1
fi

if [ ! -f "$GROUND_TRUTH_YAML" ]; then
    echo "❌ エラー: 正解YAMLファイルが見つかりません: $GROUND_TRUTH_YAML"
    exit 1
fi

# Ollamaサーバー確認
echo "🔍 Ollamaサーバー確認中..."
if curl -s "$OLLAMA_URL/api/tags" >/dev/null 2>&1; then
    echo "✅ Ollamaサーバーが起動しています"
else
    echo "⚠️  Ollamaサーバーが起動していません"
    echo "   起動コマンド: ollama serve &"
    echo ""
    read -p "続行しますか？ (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# モデル確認
echo "🔍 モデル確認中..."
if ollama list 2>/dev/null | grep -q "$MODEL"; then
    echo "✅ モデル $MODEL が利用可能です"
else
    echo "⚠️  モデル $MODEL が見つかりません"
    echo "   ダウンロードコマンド: ollama pull $MODEL"
    echo ""
    read -p "今すぐダウンロードしますか？ (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        ollama pull "$MODEL"
    else
        exit 1
    fi
fi

echo ""
echo "🚀 推移律検証評価を開始します..."
echo ""

# 評価実行
python3 evaluate_selecting_with_transitivity.py \
    --candidates_json "$CANDIDATES_JSON" \
    --ground_truth_yaml "$GROUND_TRUTH_YAML" \
    --data_type "$DATA_TYPE" \
    --model "$MODEL" \
    --ollama_url "$OLLAMA_URL" \
    --max_concurrent "$MAX_CONCURRENT"

EXIT_CODE=$?

if [ $EXIT_CODE -eq 0 ]; then
    echo ""
    echo "✅ 評価完了"
    echo ""
    
    # 結果ファイルを探す
    OUTPUT_DIR=$(dirname $(dirname "$CANDIDATES_JSON"))/evaluation_results
    LATEST_RESULT=$(ls -t "$OUTPUT_DIR"/transitivity_eval_*.jsonl 2>/dev/null | head -1)
    
    if [ -n "$LATEST_RESULT" ]; then
        echo "📊 結果ファイル: $LATEST_RESULT"
        echo ""
        echo "📈 分析を実行しますか？"
        read -p "(y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            python3 analyze_transitivity_results.py "$LATEST_RESULT" --save_violations
        fi
    fi
else
    echo ""
    echo "❌ 評価中にエラーが発生しました（終了コード: $EXIT_CODE）"
fi

echo ""
echo "完了時刻: $(date)"
echo "=========================================="
































