# トラブルシューティングガイド

## 問題: LIMIT_PAIRS=10000で無限ループしているように見える

### 原因の診断

#### 1. キャッシュファイルの確認

```bash
# キャッシュファイルの場所と状態
ls -lh /home/okayama/server_transfer_package/llama_evaluation_cache.pkl

# キャッシュファイルの更新を監視
watch -n 5 'ls -lh /home/okayama/server_transfer_package/llama_evaluation_cache.pkl'
```

**キャッシュファイルの場所**: `/home/okayama/server_transfer_package/llama_evaluation_cache.pkl`

#### 2. 実行状況の確認

```bash
# Dockerログの確認
docker logs -f llama-entity-matching-optimized

# 最新50行のみ表示
docker logs llama-entity-matching-optimized --tail 50

# プロセスの確認
ps aux | grep -E "(python|ollama)" | grep -v grep
```

#### 3. 進捗の確認

```bash
# 結果ファイルの確認
ls -lht results_person/run_1k_ite0_person/evaluation_results/

# キャッシュサイズの変化を監視（評価が進んでいるか確認）
watch -n 10 'ls -lh /home/okayama/server_transfer_package/llama_evaluation_cache.pkl && echo "---" && docker logs llama-entity-matching-optimized --tail 5'
```

---

## 解決方法

### 方法1: モデルダウンロードの完了を待つ（推奨）

現在の状況では、`llama3.1:8b`モデルのダウンロードが停滞しています。

```bash
# ダウンロード進捗を監視
docker logs -f llama-entity-matching-optimized | grep -E "(download|pull|model)"
```

**対処**:
1. ダウンロードが完了するまで待つ（数分〜数十分）
2. ダウンロード完了後、自動的に評価が開始される

### 方法2: 一旦停止して、モデルを事前ダウンロード

```bash
# 1. 現在の実行を停止
docker-compose -f docker-compose-optimized.yml down

# 2. Ollamaを直接起動してモデルをダウンロード
docker run -d --gpus all -v ollama:/root/.ollama -p 11434:11434 --name ollama ollama/ollama
docker exec -it ollama ollama pull llama3.1:8b

# 3. ダウンロード完了後、コンテナを停止
docker stop ollama
docker rm ollama

# 4. 再度実行
cd /home/okayama/server_transfer_package
./run_all_datasets_commands.sh
```

### 方法3: より小さいモデルを使用

`llama3.1:8b`の代わりに、より小さいモデルを使用してテストします。

```bash
# llama3.2:3b（より小さく、ダウンロードが速い）を使用
MODEL_NAME=llama3.2:3b \
PAIRS_CSV=results_person/run_1k_ite0_person/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv \
GROUND_TRUTH_YAML=benchmark/persons_lepizig_20241024/1k/record.yml \
OUTPUT_DIR=results_person/run_1k_ite0_person/evaluation_results \
MAX_CONCURRENT=8 \
OLLAMA_NUM_PARALLEL=6 \
LIMIT_PAIRS=100 \
docker-compose -f docker-compose-optimized.yml up --build
```

### 方法4: LIMIT_PAIRSを減らしてテスト

まず少数のペアでテストして、正常に動作するか確認します。

```bash
# 100ペアでテスト
MODEL_NAME=llama3.1:8b \
PAIRS_CSV=results_person/run_1k_ite0_person/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv \
GROUND_TRUTH_YAML=benchmark/persons_lepizig_20241024/1k/record.yml \
OUTPUT_DIR=results_person/run_1k_ite0_person/evaluation_results \
MAX_CONCURRENT=8 \
OLLAMA_NUM_PARALLEL=6 \
LIMIT_PAIRS=100 \
docker-compose -f docker-compose-optimized.yml up --build
```

---

## キャッシュの管理

### キャッシュの確認

```bash
# キャッシュファイルの内容を確認（Python）
cd /home/okayama/server_transfer_package
python3 << 'EOF'
import pickle
import os

cache_file = "llama_evaluation_cache.pkl"
if os.path.exists(cache_file):
    with open(cache_file, 'rb') as f:
        cache_data = pickle.load(f)
    print(f"キャッシュ件数: {len(cache_data)}")
    print(f"キャッシュサイズ: {os.path.getsize(cache_file) / 1024 / 1024:.2f} MB")
    
    # 最初の3件を表示
    for i, (key, value) in enumerate(list(cache_data.items())[:3]):
        print(f"\n[{i+1}] Key: {key}")
        print(f"    Value: {value}")
else:
    print("キャッシュファイルが見つかりません")
EOF
```

### キャッシュのバックアップ

```bash
# キャッシュをバックアップ
cp /home/okayama/server_transfer_package/llama_evaluation_cache.pkl \
   /home/okayama/server_transfer_package/llama_evaluation_cache_backup_$(date +%Y%m%d_%H%M%S).pkl
```

### キャッシュのクリア（必要な場合のみ）

```bash
# ⚠️ 注意: これまでの評価結果が失われます
rm /home/okayama/server_transfer_package/llama_evaluation_cache.pkl
```

### キャッシュの場所（Docker内）

Dockerコンテナ内では、キャッシュファイルは以下の場所に保存されます：
- **コンテナ内**: `/app/llama_evaluation_cache.pkl`
- **ホスト**: `/home/okayama/server_transfer_package/llama_evaluation_cache.pkl`

ボリュームマウント（`.:/app`）により、コンテナ内とホストで同じファイルが共有されます。

---

## 実行時間の推定

### CSVファイルのペア数確認

```bash
# ペア数を確認（ヘッダーを除く）
wc -l results_person/run_1k_ite0_person/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv

# または
tail -n +2 results_person/run_1k_ite0_person/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv | wc -l
```

### 推定実行時間

| 設定 | 1ペアあたりの時間 | 10,000ペアの推定時間 |
|------|------------------|---------------------|
| MAX_CONCURRENT=8 | 約2.5秒 | 約7時間 |
| MAX_CONCURRENT=6 | 約3.5秒 | 約10時間 |
| MAX_CONCURRENT=4 | 約5秒 | 約14時間 |

**注意**: 
- 初回実行時はモデルのダウンロード時間が追加される（約5-10分）
- キャッシュがある場合は、キャッシュされたペアはスキップされる

---

## 無限ループの診断

### 症状

- ログが進まない
- キャッシュファイルのサイズが変わらない
- CPU/GPU使用率が低い

### 確認コマンド

```bash
# 1. Dockerコンテナの状態
docker ps

# 2. CPU/GPU使用率
htop  # CPU
nvidia-smi  # GPU

# 3. ログの最新行
docker logs llama-entity-matching-optimized --tail 20

# 4. キャッシュの更新時刻
stat /home/okayama/server_transfer_package/llama_evaluation_cache.pkl | grep Modify

# 5. Pythonプロセスの確認
docker exec llama-entity-matching-optimized ps aux | grep python
```

### 対処方法

#### パターン1: モデルダウンロード中

**症状**: ログに`downloading`や`pull`が表示される

**対処**: ダウンロード完了を待つ（数分〜数十分）

#### パターン2: Ollama APIエラー

**症状**: ログに`Ollama API Error`や`timeout`が表示される

**対処**:
```bash
# Ollamaサーバーの再起動
docker-compose -f docker-compose-optimized.yml restart
```

#### パターン3: メモリ不足

**症状**: ログに`Out of memory`や`CUDA out of memory`が表示される

**対処**:
```bash
# MAX_CONCURRENTを減らす
MAX_CONCURRENT=4 docker-compose -f docker-compose-optimized.yml up --build
```

#### パターン4: 実際に無限ループ

**症状**: 同じログが繰り返し表示される

**対処**:
```bash
# 1. 停止
docker-compose -f docker-compose-optimized.yml down

# 2. キャッシュをバックアップ
cp llama_evaluation_cache.pkl llama_evaluation_cache_backup.pkl

# 3. ログを確認してエラーを特定
docker logs llama-entity-matching-optimized > error_log.txt

# 4. 問題を修正後、再実行
```

---

## 緊急停止

### 安全な停止

```bash
# Docker Composeで停止（推奨）
cd /home/okayama/server_transfer_package
docker-compose -f docker-compose-optimized.yml down
```

### 強制停止

```bash
# コンテナを強制停止
docker stop llama-entity-matching-optimized

# コンテナを削除
docker rm llama-entity-matching-optimized

# すべてのコンテナを停止
docker stop $(docker ps -q)
```

---

## 再開方法

### キャッシュを保持して再開

キャッシュファイルが存在する場合、自動的に読み込まれ、評価済みのペアはスキップされます。

```bash
# 単純に再実行
cd /home/okayama/server_transfer_package
./run_all_datasets_commands.sh
```

### 特定のデータセットのみ再開

```bash
# 例: Persons Leipzigのみ
MODEL_NAME=llama3.1:8b \
PAIRS_CSV=results_person/run_1k_ite0_person/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv \
GROUND_TRUTH_YAML=benchmark/persons_lepizig_20241024/1k/record.yml \
OUTPUT_DIR=results_person/run_1k_ite0_person/evaluation_results \
MAX_CONCURRENT=8 \
OLLAMA_NUM_PARALLEL=6 \
docker-compose -f docker-compose-optimized.yml up --build
```

---

## 監視コマンド集

### リアルタイム監視

```bash
# 1つのターミナルで実行
watch -n 5 'echo "=== キャッシュ ===" && ls -lh llama_evaluation_cache.pkl && echo "" && echo "=== GPU ===" && nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader && echo "" && echo "=== 最新ログ ===" && docker logs llama-entity-matching-optimized --tail 3'
```

### Tmux内で複数ウィンドウ監視

```bash
# ウィンドウ0: メイン実行
./run_all_datasets_commands.sh

# Ctrl+B → C で新規ウィンドウ
# ウィンドウ1: GPU監視
watch -n 1 nvidia-smi

# Ctrl+B → C で新規ウィンドウ
# ウィンドウ2: ログ監視
docker logs -f llama-entity-matching-optimized

# Ctrl+B → C で新規ウィンドウ
# ウィンドウ3: キャッシュ監視
watch -n 10 'ls -lh llama_evaluation_cache.pkl && echo "---" && docker ps'
```

---

## よくある質問

### Q: 10,000ペアの評価にどのくらい時間がかかりますか？

A: 約7-14時間です（設定により異なる）。

### Q: 途中で停止しても大丈夫ですか？

A: はい。キャッシュファイルに評価結果が保存されているため、再開時は続きから実行されます。

### Q: キャッシュファイルを削除すると何が起こりますか？

A: すべてのペアを最初から再評価することになります。バックアップを取ってから削除することを推奨します。

### Q: 複数のデータセットを並列実行できますか？

A: 可能ですが、GPU/メモリが不足する可能性があります。順次実行を推奨します。

### Q: モデルのダウンロードに失敗します

A: ネットワーク接続を確認してください。または、より小さいモデル（`llama3.2:3b`など）を試してください。





































