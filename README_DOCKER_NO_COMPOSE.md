# 🐳 Docker Composeなしでの実行ガイド

## 現在の状況
```bash
docker-compose --version
# Command 'docker-compose' not found
```

**解決策**: Docker Composeなしでも実験を実行できます！

## 🚀 簡単実行方法

### Step 1: 準備
```bash
cd /path/to/server_transfer_package
chmod +x run_docker_experiment.sh
```

### Step 2: 実行
```bash
# 小規模テスト（10ペア、約2-3分）
./run_docker_experiment.sh 10 2

# 中規模実験（100ペア、約10-15分）
./run_docker_experiment.sh 100 3

# 大規模実験（1000ペア、約1-2時間）
./run_docker_experiment.sh 1000 2
```

### Step 3: 監視
```bash
# 進捗確認
docker logs -f llama-experiment-YYYYMMDD_HHMMSS

# リソース使用量確認
docker stats llama-experiment-YYYYMMDD_HHMMSS
```

## 📋 手動実行方法

### イメージビルド
```bash
docker build -t llama-evaluation .
```

### 実験実行
```bash
# 結果保存用ディレクトリ作成
mkdir -p results cache

# 実験実行（例：100ペア）
docker run -d \
  --name my-llama-experiment \
  -v $(pwd)/results:/app/results_wdc/run_1k_wdc/evaluation_results \
  -v $(pwd)/cache:/app/cache \
  -e LIMIT_PAIRS=100 \
  -e MAX_CONCURRENT=3 \
  --memory=8g \
  --cpus=4 \
  llama-evaluation

# 進捗確認
docker logs -f my-llama-experiment
```

## 🔧 Docker Composeをインストールしたい場合

### Ubuntu/Debian
```bash
# 方法1: APT（簡単）
sudo apt update
sudo apt install docker-compose

# 方法2: 最新版（推奨）
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

### インストール後
```bash
docker-compose --version
docker-compose up  # 通常の方法で実行可能
```

## 📊 実行パラメータ

| パラメータ | 説明 | 推奨値 |
|-----------|------|--------|
| LIMIT_PAIRS | 評価ペア数 | 10（テスト）、100（開発）、1000（本格） |
| MAX_CONCURRENT | 同時実行数 | 1-3（共用サーバー） |

## 🔍 監視・管理

### 実行状況確認
```bash
docker ps                    # 実行中のコンテナ
docker logs -f <container>   # リアルタイムログ
docker stats <container>     # リソース使用量
```

### 実験停止・削除
```bash
docker stop <container>      # 停止
docker rm <container>        # 削除
docker rmi llama-evaluation  # イメージ削除
```

## 📁 結果確認

```bash
# 結果ファイル確認
ls -la results/

# レポート確認
cat results/llama_eval_*_report.txt
```

## 🧹 クリーンアップ

```bash
# 実験完了後の削除
docker container prune -f
docker image prune -a -f
docker system prune -a -f
```

---

**Docker Composeがなくても問題なく実験を実行できます！**

