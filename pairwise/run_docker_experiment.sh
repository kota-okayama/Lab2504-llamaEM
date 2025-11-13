#!/bin/bash
# Docker Composeなしでの実験実行スクリプト

set -e

# 設定
IMAGE_NAME="llama-evaluation"
CONTAINER_NAME="llama-experiment-$(date +%Y%m%d_%H%M%S)"
LIMIT_PAIRS=${1:-100}  # 第1引数で指定、デフォルト100
MAX_CONCURRENT=${2:-3} # 第2引数で指定、デフォルト3

echo "=== Docker実験開始 ==="
echo "ペア数: $LIMIT_PAIRS"
echo "同時実行数: $MAX_CONCURRENT"
echo "コンテナ名: $CONTAINER_NAME"
echo "開始時刻: $(date)"

# 結果ディレクトリ作成
mkdir -p results cache

# 権限設定（共用サーバー対応）
chmod 755 results cache

# イメージビルド
echo "Dockerイメージをビルド中..."
if ! docker build -t $IMAGE_NAME .; then
    echo "エラー: Dockerイメージのビルドに失敗しました"
    exit 1
fi

echo "✓ イメージビルド完了"

# 実験実行
echo "実験を開始します..."
docker run -d \
  --name $CONTAINER_NAME \
  -v $(pwd)/results:/app/results_wdc/run_1k_wdc/evaluation_results \
  -v $(pwd)/cache:/app/cache \
  -e LIMIT_PAIRS=$LIMIT_PAIRS \
  -e MAX_CONCURRENT=$MAX_CONCURRENT \
  --memory=8g \
  --cpus=4 \
  --restart=no \
  $IMAGE_NAME

if [ $? -eq 0 ]; then
    echo "✓ コンテナが正常に起動しました"
    echo ""
    echo "=== 監視・管理コマンド ==="
    echo "進捗確認: docker logs -f $CONTAINER_NAME"
    echo "リソース監視: docker stats $CONTAINER_NAME"
    echo "実験停止: docker stop $CONTAINER_NAME"
    echo "コンテナ削除: docker rm $CONTAINER_NAME"
    echo ""
    
    # 少し待ってからログを表示
    echo "初期ログを表示中..."
    sleep 5
    docker logs $CONTAINER_NAME
    
    echo ""
    echo "=== 実験実行中 ==="
    echo "バックグラウンドで実行中です。"
    echo "リアルタイムログを見るには: docker logs -f $CONTAINER_NAME"
    
else
    echo "エラー: コンテナの起動に失敗しました"
    exit 1
fi

