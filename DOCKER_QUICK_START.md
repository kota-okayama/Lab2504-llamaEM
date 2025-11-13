# 🐳 Docker環境でのクイックスタート

## 共用サーバー対応 - 環境汚染なしの実行方法

### 📦 転送パッケージ内容（Docker対応版）
```
server_transfer_package/
├── Dockerfile                              # Docker設定
├── docker-compose.yml                      # Docker Compose設定  
├── docker_run_script.sh                    # Docker内実行スクリプト
├── DOCKER_SETUP_GUIDE.md                   # 詳細ガイド
├── test_llama_evaluation_clean.py          # メイン評価スクリプト
├── requirements.txt                         # Python依存関係
└── [データファイル...]
```

## 🚀 3ステップで実行

### Step 1: ファイル転送
VSコードのリモートデスクトップで `server_transfer_package/` をサーバーにコピー

### Step 2: Docker環境準備
```bash
cd /path/to/server_transfer_package

# 結果保存用ディレクトリ作成
mkdir -p results cache

# 権限確認
docker --version
docker-compose --version
```

### Step 3: 実験実行
```bash
# 小規模テスト（10ペア、2-3分）
docker-compose build
docker run --rm \
  -v $(pwd)/results:/app/results_wdc/run_1k_wdc/evaluation_results \
  -e LIMIT_PAIRS=10 \
  -e MAX_CONCURRENT=2 \
  $(docker build -q .)

# 中規模実験（100ペア、10-15分）
docker-compose up

# 長時間実験（バックグラウンド）
docker-compose up -d
docker-compose logs -f
```

## ⚙️ 共用サーバー向け設定

### リソース制限（重要）
```yaml
# docker-compose.yml で設定済み
memory: 8G     # 最大メモリ使用量
cpus: '4.0'    # 最大CPU使用量
```

### 実行パラメータ調整
```bash
# 環境変数で調整可能
LIMIT_PAIRS=100      # 評価ペア数
MAX_CONCURRENT=2     # 同時実行数（共用サーバーでは少なめ推奨）
```

## 📊 実行時間目安

| 設定 | 時間 | メモリ | 用途 |
|------|------|--------|------|
| 10ペア | 2-3分 | 2GB | テスト |
| 100ペア | 10-15分 | 4GB | 開発 |
| 500ペア | 1-2時間 | 6GB | 中規模 |
| 全ペア(6147) | 10-15時間 | 8GB | 本格実験 |

## 🔍 監視・確認

```bash
# 実行状況確認
docker ps

# ログ確認
docker logs -f <container_name>

# リソース使用量確認
docker stats

# 結果確認
ls -la results/
cat results/llama_eval_*_report.txt
```

## 🧹 実験完了後のクリーンアップ

```bash
# コンテナ停止
docker-compose down

# 不要なイメージ削除（共用サーバーでは重要）
docker system prune -a
```

## ⚠️ 共用サーバーでの注意点

1. **リソース監視**: `docker stats` で使用量を定期確認
2. **長時間実行**: バックグラウンド実行（`-d`オプション）を使用
3. **クリーンアップ**: 実験後は必ずコンテナ・イメージを削除
4. **他ユーザーへの配慮**: 高負荷時間帯を避ける

---

**Docker使用により、ホストシステムを汚染することなく安全に実験を実行できます！**

