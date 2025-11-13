# Docker リソース制限緩和ガイド

## 🔍 現在の状況

**Docker Desktop設定:**
- CPU: 8コア ✅
- メモリ: 7.654GB ⚠️ (推奨16GB)
- 利用可能リソース: 十分

**問題:** メモリが推奨値より少ない

## 🚀 リソース制限緩和の方法

### 1. Docker Compose設定の変更

#### 方法A: 制限を緩和 (推奨)
```bash
cd /Users/kasiwamochi/Document/Lab2501/server_transfer_package
docker-compose up --build
```

#### 方法B: 制限を完全削除 (最大性能)
```bash
cd /Users/kasiwamochi/Document/Lab2501/server_transfer_package
docker-compose -f docker-compose-unlimited.yml up --build
```

### 2. Docker Desktop設定の最適化

#### macOS Docker Desktop設定:
1. **Docker Desktop を開く**
2. **Settings (⚙️) → Resources → Advanced**
3. **以下を設定:**
   - **Memory: 12GB** (現在7.6GB → 推奨12GB以上)
   - **CPUs: 8** (現在8 ✅)
   - **Swap: 2GB**
   - **Disk image size: 100GB**

### 3. 段階的なリソース増加テスト

#### ステップ1: メモリ増加テスト
```bash
# Docker Desktopでメモリを12GBに設定後
docker-compose up --build
```

#### ステップ2: 無制限版テスト
```bash
docker-compose -f docker-compose-unlimited.yml up --build
```

#### ステップ3: 直接Dockerコマンド
```bash
docker run -it --rm \
  --memory=12g \
  --cpus=8 \
  -v "$(pwd)/results:/app/results" \
  -v "$(pwd)/cache:/app/cache" \
  server_transfer_package-llama-evaluation
```

## 📊 設定比較

| 設定 | CPU | メモリ | 同時実行 | 推奨用途 |
|------|-----|--------|----------|----------|
| 元の設定 | 4コア | 8GB | 2 | 共用サーバー |
| 緩和版 | 8コア | 16GB | 1 | 専用サーバー |
| 無制限版 | 無制限 | 無制限 | 1 | 最大性能 |

## 🔧 トラブルシューティング

### タイムアウトが続く場合:

1. **Ollama設定の調整:**
```bash
export OLLAMA_KEEP_ALIVE=30m
export OLLAMA_NUM_PARALLEL=1
export OLLAMA_MAX_LOADED_MODELS=1
```

2. **評価ペア数を段階的に増加:**
```bash
# 1ペアから開始
LIMIT_PAIRS=1 docker-compose up

# 成功したら5ペア
LIMIT_PAIRS=5 docker-compose up

# 成功したら10ペア
LIMIT_PAIRS=10 docker-compose up
```

3. **ローカル実行との比較:**
```bash
# ローカルで同じペア数をテスト
python3 test_llama_evaluation_clean.py --limit_pairs 5
```

## 🎯 推奨アプローチ

### 段階1: Docker Desktop設定変更
1. メモリを12GBに増加
2. 緩和版で5ペアテスト

### 段階2: 無制限版テスト
1. 無制限版で5ペアテスト
2. 成功したら10ペア、20ペアと増加

### 段階3: 本格実行
1. 100ペアで安定性確認
2. 全ペア(6145)実行

## 📈 期待される改善

| 項目 | 改善前 | 改善後 |
|------|--------|--------|
| API応答時間 | タイムアウト | 5-15秒/ペア |
| メモリ使用量 | 制限あり | 最適化 |
| 成功率 | 0% | 90%+ |
| 総実行時間 | 失敗 | 2-5時間 |
