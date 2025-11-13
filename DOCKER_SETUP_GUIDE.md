# Docker環境でのLlama実験セットアップガイド

## 🐳 Docker使用の利点（共用サーバー向け）

- **環境汚染防止**: ホストシステムに影響を与えない
- **依存関係の分離**: 他のプロジェクトと競合しない
- **リソース制限**: メモリ・CPU使用量を制御可能
- **再現性**: 同一環境での実行が保証される
- **クリーンアップ**: 実験後の完全な環境削除が可能

## 📋 前提条件

### サーバー側で必要なもの:
- Docker Engine (20.10+)
- Docker Compose (2.0+)
- 最低8GB RAM（推奨）
- 10GB以上の空きディスク容量

### 権限確認:
```bash
# Dockerが使用可能か確認
docker --version
docker-compose --version

# 権限確認（sudoなしで実行できるか）
docker ps
```

## 🚀 セットアップ手順

### 1. ファイル転送
以下のファイルをサーバーに転送：
```
Lab2501_Docker/
├── Dockerfile                    # Docker設定
├── docker-compose.yml           # Docker Compose設定
├── docker_run_script.sh         # Docker内実行スクリプト
├── test_llama_evaluation_clean.py
├── requirements.txt
├── benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml
└── results_wdc/run_1k_wdc/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv
```

### 2. ディレクトリ作成
```bash
cd /path/to/Lab2501_Docker
mkdir -p results cache
```

### 3. Docker実行

#### 方法A: Docker Compose使用（推奨）
```bash
# イメージビルド
docker-compose build

# 実験実行（100ペア）
docker-compose up

# バックグラウンド実行
docker-compose up -d

# ログ確認
docker-compose logs -f
```

#### 方法B: Docker直接実行
```bash
# イメージビルド
docker build -t llama-evaluation .

# 実験実行
docker run --rm \
  -v $(pwd)/results:/app/results_wdc/run_1k_wdc/evaluation_results \
  -v $(pwd)/cache:/app/cache \
  -e LIMIT_PAIRS=100 \
  -e MAX_CONCURRENT=3 \
  llama-evaluation
```

## ⚙️ 設定カスタマイズ

### 環境変数での調整
```bash
# docker-compose.yml または実行時に設定
LIMIT_PAIRS=500        # 評価ペア数
MAX_CONCURRENT=2       # 同時実行数（共用サーバーでは少なめ推奨）
```

### リソース制限の調整
```yaml
# docker-compose.yml内で調整
deploy:
  resources:
    limits:
      memory: 4G       # メモリ制限（共用サーバーに応じて調整）
      cpus: '2.0'      # CPU制限
```

## 📊 実行パターン

### 小規模テスト（10ペア）
```bash
docker run --rm \
  -v $(pwd)/results:/app/results_wdc/run_1k_wdc/evaluation_results \
  -e LIMIT_PAIRS=10 \
  llama-evaluation
```

### 中規模実験（500ペア）
```bash
docker-compose up -d
# または
docker run -d \
  -v $(pwd)/results:/app/results_wdc/run_1k_wdc/evaluation_results \
  -v $(pwd)/cache:/app/cache \
  -e LIMIT_PAIRS=500 \
  -e MAX_CONCURRENT=2 \
  --name llama-experiment \
  llama-evaluation
```

### 全ペア実験（6147ペア）
```bash
# 長時間実行用
docker run -d \
  -v $(pwd)/results:/app/results_wdc/run_1k_wdc/evaluation_results \
  -v $(pwd)/cache:/app/cache \
  -e LIMIT_PAIRS=6147 \
  -e MAX_CONCURRENT=1 \
  --name llama-full-experiment \
  llama-evaluation

# 進捗確認
docker logs -f llama-full-experiment
```

## 📁 結果の確認

### 実行中の監視
```bash
# ログ確認
docker logs -f <container_name>

# リソース使用量確認
docker stats <container_name>

# コンテナ内に入る（デバッグ用）
docker exec -it <container_name> /bin/bash
```

### 結果ファイル
```bash
# 結果ディレクトリの確認
ls -la results/

# 結果ファイルの内容確認
cat results/llama_eval_llama3.1_*_report.txt
```

## 🔧 トラブルシューティング

### メモリ不足の場合
```bash
# より軽量な設定
docker run --rm \
  -m 4g \
  -v $(pwd)/results:/app/results_wdc/run_1k_wdc/evaluation_results \
  -e LIMIT_PAIRS=50 \
  -e MAX_CONCURRENT=1 \
  llama-evaluation
```

### ディスク容量不足の場合
```bash
# 不要なイメージ・コンテナの削除
docker system prune -a

# Llamaモデルサイズの確認
docker exec <container_name> ollama list
```

### 権限エラーの場合
```bash
# 結果ディレクトリの権限修正
sudo chown -R $USER:$USER results/ cache/

# または実行時にユーザー指定
docker run --rm \
  --user $(id -u):$(id -g) \
  -v $(pwd)/results:/app/results_wdc/run_1k_wdc/evaluation_results \
  llama-evaluation
```

## 🧹 クリーンアップ

### 実験完了後の削除
```bash
# コンテナ停止・削除
docker-compose down

# イメージ削除
docker rmi llama-evaluation

# 全体クリーンアップ
docker system prune -a
```

## 📈 性能目安（Docker環境）

| ペア数 | 推定時間 | メモリ使用量 | 推奨設定 |
|--------|----------|--------------|----------|
| 10     | 1-2分    | 2-3GB        | テスト用 |
| 100    | 10-15分  | 3-4GB        | 開発用   |
| 500    | 1-2時間  | 4-6GB        | 中規模   |
| 6147   | 10-15時間| 6-8GB        | 本格実験 |

## 🔒 共用サーバーでの注意点

1. **リソース制限**: 他のユーザーに迷惑をかけないよう適切に設定
2. **長時間実行**: バックグラウンド実行とログ監視を活用
3. **ディスク使用量**: 定期的なクリーンアップを実施
4. **ネットワーク**: 必要最小限のポート公開

---

**推奨実行順序**: 小規模テスト → 中規模実験 → 本格実験
