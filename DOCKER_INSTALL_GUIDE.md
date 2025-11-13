# Docker & Docker Compose インストールガイド

## 🐳 サーバーでのDocker環境セットアップ

### 現在の状況
```bash
docker-compose --version
# Command 'docker-compose' not found
```

## 📋 インストール方法（選択肢）

### 方法1: APTでインストール（Ubuntu/Debian）
```bash
# システム更新
sudo apt update

# Docker Composeインストール
sudo apt install docker-compose

# バージョン確認
docker-compose --version
```

### 方法2: 最新版を直接インストール（推奨）
```bash
# 最新のDocker Composeをダウンロード
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose

# 実行権限付与
sudo chmod +x /usr/local/bin/docker-compose

# バージョン確認
docker-compose --version
```

### 方法3: Snapでインストール
```bash
sudo snap install docker
```

## 🚀 Docker Composeなしでの実行方法

Docker Composeがインストールできない場合の代替方法：

### 直接Dockerコマンドでの実行

#### Step 1: イメージビルド
```bash
cd /path/to/server_transfer_package
docker build -t llama-evaluation .
```

#### Step 2: 結果保存用ディレクトリ作成
```bash
mkdir -p results cache
```

#### Step 3: 実験実行

##### 小規模テスト（10ペア）
```bash
docker run --rm \
  -v $(pwd)/results:/app/results_wdc/run_1k_wdc/evaluation_results \
  -v $(pwd)/cache:/app/cache \
  -e LIMIT_PAIRS=10 \
  -e MAX_CONCURRENT=2 \
  llama-evaluation
```

##### 中規模実験（100ペア）
```bash
docker run --rm \
  -v $(pwd)/results:/app/results_wdc/run_1k_wdc/evaluation_results \
  -v $(pwd)/cache:/app/cache \
  -e LIMIT_PAIRS=100 \
  -e MAX_CONCURRENT=3 \
  llama-evaluation
```

##### 長時間実験（バックグラウンド）
```bash
docker run -d \
  --name llama-experiment \
  -v $(pwd)/results:/app/results_wdc/run_1k_wdc/evaluation_results \
  -v $(pwd)/cache:/app/cache \
  -e LIMIT_PAIRS=1000 \
  -e MAX_CONCURRENT=2 \
  --memory=8g \
  --cpus=4 \
  llama-evaluation

# 進捗確認
docker logs -f llama-experiment
```

## 📝 実行用スクリプト作成

Docker Composeの代わりに使用できるスクリプトを作成：

### `run_docker_experiment.sh`
```bash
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

# 結果ディレクトリ作成
mkdir -p results cache

# イメージビルド
echo "Dockerイメージをビルド中..."
docker build -t $IMAGE_NAME .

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
  $IMAGE_NAME

echo "バックグラウンドで実行中..."
echo "進捗確認: docker logs -f $CONTAINER_NAME"
echo "停止: docker stop $CONTAINER_NAME"
echo "削除: docker rm $CONTAINER_NAME"

# 少し待ってからログを表示
sleep 5
docker logs $CONTAINER_NAME
```

### 使用方法
```bash
# スクリプトに実行権限付与
chmod +x run_docker_experiment.sh

# 実行例
./run_docker_experiment.sh 10 2    # 10ペア、同時実行2
./run_docker_experiment.sh 100 3   # 100ペア、同時実行3
./run_docker_experiment.sh 1000 2  # 1000ペア、同時実行2
```

## 🔍 監視・管理コマンド

### 実行状況確認
```bash
# 実行中のコンテナ確認
docker ps

# ログ確認
docker logs -f <container_name>

# リソース使用量確認
docker stats <container_name>
```

### 実験停止・削除
```bash
# 実験停止
docker stop <container_name>

# コンテナ削除
docker rm <container_name>

# イメージ削除
docker rmi llama-evaluation
```

## 🧹 クリーンアップ

### 実験完了後
```bash
# 停止したコンテナをすべて削除
docker container prune

# 不要なイメージ削除
docker image prune -a

# システム全体のクリーンアップ
docker system prune -a
```

## ⚠️ トラブルシューティング

### 権限エラーの場合
```bash
# Dockerグループに追加（要再ログイン）
sudo usermod -aG docker $USER

# または sudo で実行
sudo docker run ...
```

### メモリ不足の場合
```bash
# メモリ制限を減らす
docker run --memory=4g ...

# 同時実行数を減らす
-e MAX_CONCURRENT=1
```

---

**推奨**: まず小規模テスト（10ペア）で動作確認してから本格実験を実行

