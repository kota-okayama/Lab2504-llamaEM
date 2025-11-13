# バックグラウンド実行ガイド

WIFI環境から離れても実行が継続されるように、Docker Composeをバックグラウンドで実行する方法を説明します。

## クイックスタート（推奨）

### 方法1: 自動最適化スクリプトを使用（最も簡単）

```bash
cd /home/okayama/server_transfer_package
./run_background_optimized.sh
```

このスクリプトは以下を自動的に行います:
- システムスペック（CPU、メモリ、GPU）を検出
- 最適な同時実行数を自動計算
- screen/tmux/nohupから実行方法を選択

### 方法2: 手動でカスタム設定

```bash
cd /home/okayama/server_transfer_package

# 環境変数で設定をカスタマイズ
export MODEL_NAME=llama3.1:70b
export LIMIT_PAIRS=1000
export MAX_CONCURRENT=6        # 同時実行タスク数
export OLLAMA_NUM_PARALLEL=4   # Ollama並列処理数

# 実行方法を選択
EXECUTION_METHOD=1 ./run_background_optimized.sh
```

## 詳細な実行方法

### A. Screen を使用（推奨）

**利点**: セッション管理が簡単、複数のウィンドウを扱える

```bash
# 1. Screenセッションを開始
screen -S llama_experiment

# 2. Docker Composeを実行
MODEL_NAME=llama3.1:70b docker-compose -f docker-compose-optimized.yml up --build

# 3. デタッチ（切断）してバックグラウンド化
# Ctrl+A を押してから D を押す

# 4. 再接続したい場合
screen -r llama_experiment

# 5. セッション一覧を確認
screen -ls
```

### B. Tmux を使用

**利点**: より高機能なセッション管理、画面分割が可能

```bash
# 1. Tmuxセッションを開始
tmux new -s llama_experiment

# 2. Docker Composeを実行
MODEL_NAME=llama3.1:70b docker-compose -f docker-compose-optimized.yml up --build

# 3. デタッチ（切断）してバックグラウンド化
# Ctrl+B を押してから D を押す

# 4. 再接続したい場合
tmux attach -t llama_experiment

# 5. セッション一覧を確認
tmux ls
```

### C. Nohup を使用

**利点**: シンプル、追加ツール不要

```bash
# バックグラウンドで実行（ログファイルに出力）
nohup MODEL_NAME=llama3.1:70b docker-compose -f docker-compose-optimized.yml up --build > docker_run.log 2>&1 &

# ログを確認
tail -f docker_run.log

# プロセスを確認
ps aux | grep docker-compose

# 停止する場合
docker-compose -f docker-compose-optimized.yml down
```

## 同時実行数の最適化

### llama3.1:70b モデルの場合

70Bパラメータの大規模モデルのため、メモリと計算リソースに注意が必要です。

#### 推奨設定

| システム構成 | MAX_CONCURRENT | OLLAMA_NUM_PARALLEL | 説明 |
|------------|----------------|---------------------|------|
| デュアル RTX 3090 (24GB x2) | 6-8 | 4-6 | GPU 2枚で並列処理 |
| シングル RTX 3090 (24GB) | 3-4 | 2-3 | GPU 1枚で慎重に |
| CPU のみ（64GB RAM） | 2-3 | 2 | CPUモードは非常に遅い |

#### カスタム設定方法

```bash
# デュアルGPU構成の例
export MAX_CONCURRENT=8
export OLLAMA_NUM_PARALLEL=6

# シングルGPU構成の例
export MAX_CONCURRENT=4
export OLLAMA_NUM_PARALLEL=3

# 実行
MODEL_NAME=llama3.1:70b docker-compose -f docker-compose-optimized.yml up --build
```

### 設定パラメータの説明

- **MAX_CONCURRENT**: Pythonスクリプト側の同時実行タスク数
  - 高すぎる → メモリ不足、OOMエラー
  - 低すぎる → リソースが活用されない
  
- **OLLAMA_NUM_PARALLEL**: Ollama側の並列リクエスト処理数
  - 高すぎる → GPUメモリ不足
  - 低すぎる → GPU使用率が低い

- **推奨値の決定方法**:
  ```
  MAX_CONCURRENT = min(CPU_CORES / 3, GPU_COUNT * 4)
  OLLAMA_NUM_PARALLEL = GPU_COUNT * 2-3
  ```

## 実行状況の監視

### Docker コンテナの状態確認

```bash
# コンテナの状態
docker ps

# コンテナのログをリアルタイム表示
docker logs -f llama-entity-matching-optimized

# リソース使用状況
docker stats
```

### GPU使用状況の監視

```bash
# リアルタイム監視
watch -n 1 nvidia-smi

# または
nvidia-smi dmon
```

### システムリソースの監視

```bash
# CPU・メモリ使用率
htop

# ディスクI/O
iotop
```

## トラブルシューティング

### 1. メモリ不足エラー

```bash
# MAX_CONCURRENTを下げる
export MAX_CONCURRENT=4
export OLLAMA_NUM_PARALLEL=2
```

### 2. GPU メモリ不足

```bash
# OLLAMA_NUM_PARALLELを下げる
export OLLAMA_NUM_PARALLEL=2

# または、1つのGPUのみ使用
export CUDA_VISIBLE_DEVICES=0
```

### 3. 実行が停止しない

```bash
# コンテナを停止
docker-compose -f docker-compose-optimized.yml down

# 強制停止
docker stop llama-entity-matching-optimized
docker rm llama-entity-matching-optimized
```

### 4. Screen/Tmux セッションが見つからない

```bash
# Screenセッション一覧
screen -ls

# 孤立したセッションの復旧
screen -rd

# Tmuxセッション一覧
tmux ls

# Tmuxセッションの強制アタッチ
tmux attach -t llama_experiment -d
```

## 実行例

### 例1: デュアルGPUで1000ペアを評価

```bash
cd /home/okayama/server_transfer_package

# Screen セッションで実行
screen -S llama_1k

# 設定して実行
MODEL_NAME=llama3.1:70b \
LIMIT_PAIRS=1000 \
MAX_CONCURRENT=8 \
OLLAMA_NUM_PARALLEL=6 \
docker-compose -f docker-compose-optimized.yml up --build

# Ctrl+A, D でデタッチ
```

### 例2: 自動最適化で実行

```bash
cd /home/okayama/server_transfer_package

# 環境変数を設定
export MODEL_NAME=llama3.1:70b
export LIMIT_PAIRS=500

# スクリプト実行（システムスペックに基づいて自動最適化）
./run_background_optimized.sh

# 選択: 1 (screen) を選択
```

### 例3: Nohupでシンプルに実行

```bash
cd /home/okayama/server_transfer_package

nohup MODEL_NAME=llama3.1:70b \
  MAX_CONCURRENT=6 \
  OLLAMA_NUM_PARALLEL=4 \
  LIMIT_PAIRS=1000 \
  docker-compose -f docker-compose-optimized.yml up --build \
  > llama_run_$(date +%Y%m%d_%H%M%S).log 2>&1 &

# ログ確認
tail -f llama_run_*.log
```

## ベストプラクティス

1. **初回実行はテスト**: まず少数ペア（5-10個）で動作確認
   ```bash
   export LIMIT_PAIRS=5
   export MAX_CONCURRENT=2
   ```

2. **リソース監視**: 実行中はGPU・メモリ使用率を監視
   ```bash
   watch -n 1 nvidia-smi
   ```

3. **段階的に増加**: 同時実行数を徐々に増やして最適値を見つける
   - MAX_CONCURRENT: 2 → 4 → 6 → 8
   - システムが安定する最大値を採用

4. **ログの保存**: 実行ログは必ず保存
   ```bash
   # Screen/Tmuxでも、ログをファイルに保存
   docker-compose -f docker-compose-optimized.yml up --build 2>&1 | tee run.log
   ```

5. **定期的な確認**: 長時間実行の場合、定期的に進捗を確認
   ```bash
   # 結果ファイルの確認
   ls -lh results/
   
   # 最新の結果を表示
   tail -20 results/llama_eval_*.json
   ```

## 参考情報

- Docker Compose: https://docs.docker.com/compose/
- Screen ユーザーマニュアル: `man screen`
- Tmux ユーザーマニュアル: `man tmux`
- Ollama ドキュメント: https://ollama.ai/











































