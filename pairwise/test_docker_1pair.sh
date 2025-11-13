#!/bin/bash
# Docker環境での1ペアテスト用スクリプト

set -e

echo "=== Docker環境での1ペアテスト ==="
echo "開始時刻: $(date)"

# 設定
IMAGE_NAME="llama-evaluation-test"
CONTAINER_NAME="llama-test-1pair-$(date +%Y%m%d_%H%M%S)"
LIMIT_PAIRS=1
MAX_CONCURRENT=1

echo "設定:"
echo "  イメージ名: $IMAGE_NAME"
echo "  コンテナ名: $CONTAINER_NAME"
echo "  ペア数: $LIMIT_PAIRS"
echo "  同時実行数: $MAX_CONCURRENT"

# 結果ディレクトリ作成
mkdir -p results cache
chmod 755 results cache

echo ""
echo "=== Step 1: Dockerイメージビルド ==="
if docker build -t $IMAGE_NAME .; then
    echo "✓ イメージビルド成功"
else
    echo "✗ イメージビルドに失敗しました"
    exit 1
fi

echo ""
echo "=== Step 2: 1ペアテスト実行 ==="
docker run --rm \
  --name $CONTAINER_NAME \
  -v $(pwd)/results:/app/results_wdc/run_1k_wdc/evaluation_results \
  -v $(pwd)/cache:/app/cache \
  -e LIMIT_PAIRS=$LIMIT_PAIRS \
  -e MAX_CONCURRENT=$MAX_CONCURRENT \
  --memory=4g \
  --cpus=2 \
  $IMAGE_NAME

EXIT_CODE=$?

echo ""
echo "=== Step 3: 結果確認 ==="
if [ $EXIT_CODE -eq 0 ]; then
    echo "✓ 1ペアテストが正常に完了しました"
    
    # 結果ファイルの確認
    echo ""
    echo "生成された結果ファイル:"
    if ls results/llama_eval_* 2>/dev/null; then
        echo ""
        echo "詳細結果CSV:"
        find results/ -name "*_details.csv" -exec head -3 {} \;
        
        echo ""
        echo "レポートファイル（抜粋）:"
        find results/ -name "*_report.txt" -exec head -15 {} \;
        
        echo ""
        echo "ファイルサイズ:"
        ls -lh results/llama_eval_*
    else
        echo "警告: 結果ファイルが見つかりません"
    fi
    
    # キャッシュファイルの確認
    if [ -f cache/llama_evaluation_cache.pkl ]; then
        echo ""
        echo "キャッシュファイル: $(ls -lh cache/llama_evaluation_cache.pkl)"
    fi
    
else
    echo "✗ 1ペアテストが失敗しました (終了コード: $EXIT_CODE)"
    
    # エラーログの確認
    echo ""
    echo "Docker ログ:"
    docker logs $CONTAINER_NAME 2>/dev/null || echo "ログを取得できませんでした"
fi

echo ""
echo "=== Step 4: クリーンアップ ==="
# イメージ削除（テスト用なので削除）
docker rmi $IMAGE_NAME 2>/dev/null || echo "イメージ削除をスキップ"

echo "終了時刻: $(date)"
echo "=== テスト完了 ==="
