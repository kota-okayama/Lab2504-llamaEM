# Tmux手動管理ガイド

## 📋 実行手順

### 1. Tmuxセッションの作成

```bash
# セッション名を指定して新規作成
tmux new -s llama_eval

# または、日時付きのセッション名で作成
tmux new -s llama_$(date +%m%d_%H%M%S)
```

### 2. 作業ディレクトリに移動

```bash
cd /home/okayama/server_transfer_package
```

### 3. スクリプトを実行

```bash
./run_all_datasets_commands.sh
```

または、手動で1つずつ実行する場合は以下のコマンドを順番に実行してください。

---

## 🔧 個別実行コマンド

### [1/4] Bib Kyoto

```bash
cd /home/okayama/server_transfer_package

MODEL_NAME=llama3.1:8b \
PAIRS_CSV=results_bibkyoto/run_1k_ite0_kyoto/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv \
GROUND_TRUTH_YAML=benchmark/bib_kyoto_20241024/1k/record.yml \
OUTPUT_DIR=results_bibkyoto/run_1k_ite0_kyoto/evaluation_results \
MAX_CONCURRENT=8 \
OLLAMA_NUM_PARALLEL=6 \
docker-compose -f docker-compose-optimized.yml up --build
```

### [2/4] Music Leipzig

```bash
cd /home/okayama/server_transfer_package

MODEL_NAME=llama3.1:8b \
PAIRS_CSV=results_music/run_1k_ite0_music/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv \
GROUND_TRUTH_YAML=benchmark/music_lepizig_20241024/1k/record.yml \
OUTPUT_DIR=results_music/run_1k_ite0_music/evaluation_results \
MAX_CONCURRENT=8 \
OLLAMA_NUM_PARALLEL=6 \
docker-compose -f docker-compose-optimized.yml up --build
```

### [3/4] Persons Leipzig

```bash
cd /home/okayama/server_transfer_package

MODEL_NAME=llama3.1:8b \
PAIRS_CSV=results_person/run_1k_ite0_person/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv \
GROUND_TRUTH_YAML=benchmark/persons_lepizig_20241024/1k/record.yml \
OUTPUT_DIR=results_person/run_1k_ite0_person/evaluation_results \
MAX_CONCURRENT=8 \
OLLAMA_NUM_PARALLEL=6 \
docker-compose -f docker-compose-optimized.yml up --build
```

### [4/4] Walmart-Amazon

```bash
cd /home/okayama/server_transfer_package

MODEL_NAME=llama3.1:8b \
PAIRS_CSV=results_walmart-amazon/run_1k_ite0_walmart-amazon/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv \
GROUND_TRUTH_YAML=benchmark/product_walmart_amazon/1k/test_subset_1.yml \
OUTPUT_DIR=results_walmart-amazon/run_1k_ite0_walmart-amazon/evaluation_results \
MAX_CONCURRENT=8 \
OLLAMA_NUM_PARALLEL=6 \
docker-compose -f docker-compose-optimized.yml up --build
```

---

## 💡 Tmux操作方法

### 基本操作

| 操作 | コマンド |
|------|----------|
| デタッチ（切断） | `Ctrl+B` → `D` |
| セッション一覧 | `tmux ls` |
| セッションに再接続 | `tmux attach -t llama_eval` |
| セッション名変更 | `Ctrl+B` → `:` → `rename-session 新しい名前` |
| セッション削除 | `tmux kill-session -t llama_eval` |

### スクロール操作（重要！）

Tmux内でログをスクロールして見る方法：

#### 方法1: コピーモード（スクロールモード）

1. **コピーモードに入る**: `Ctrl+B` → `[`
2. **スクロール操作**:
   - `↑` `↓` : 1行ずつスクロール
   - `Page Up` / `Page Down` : ページ単位でスクロール
   - `Ctrl+U` / `Ctrl+D` : 半ページ単位でスクロール
   - `g` : 最初の行へ移動
   - `G` : 最後の行へ移動
3. **終了**: `q` または `Esc`

#### 方法2: マウススクロール有効化（推奨）

Tmuxセッション内で以下のコマンドを実行：

```bash
# 現在のセッションでマウスを有効化
tmux set -g mouse on
```

または、永続的に設定する場合は `~/.tmux.conf` に追加：

```bash
# ~/.tmux.conf に追記
echo "set -g mouse on" >> ~/.tmux.conf

# 設定を再読み込み（既存セッション内で実行）
tmux source-file ~/.tmux.conf
```

マウスを有効にすると：
- マウスホイールでスクロール可能
- ペインをマウスでクリックして選択可能
- ペイン境界をドラッグしてリサイズ可能

### ウィンドウ操作（オプション）

| 操作 | コマンド |
|------|----------|
| 新規ウィンドウ作成 | `Ctrl+B` → `C` |
| 次のウィンドウ | `Ctrl+B` → `N` |
| 前のウィンドウ | `Ctrl+B` → `P` |
| ウィンドウ番号で移動 | `Ctrl+B` → `0-9` |
| ウィンドウ一覧 | `Ctrl+B` → `W` |

### ペイン操作（オプション）

| 操作 | コマンド |
|------|----------|
| 横分割 | `Ctrl+B` → `"` |
| 縦分割 | `Ctrl+B` → `%` |
| ペイン移動 | `Ctrl+B` → `矢印キー` |
| ペイン閉じる | `Ctrl+B` → `X` |

---

## 📊 監視用コマンド

### GPU使用率の監視（別ターミナル推奨）

```bash
watch -n 1 nvidia-smi
```

### Dockerログの確認

```bash
docker logs -f llama-entity-matching-optimized
```

### 結果ディレクトリの確認

```bash
ls -lh results_bibkyoto/run_1k_ite0_kyoto/evaluation_results/
ls -lh results_music/run_1k_ite0_music/evaluation_results/
ls -lh results_person/run_1k_ite0_person/evaluation_results/
ls -lh results_walmart-amazon/run_1k_ite0_walmart-amazon/evaluation_results/
```

---

## 🛑 緊急停止

### Docker Composeの停止

```bash
cd /home/okayama/server_transfer_package
docker-compose -f docker-compose-optimized.yml down
```

### 実行中のコンテナを強制停止

```bash
docker stop $(docker ps -q)
```

---

## 📝 実行例

```bash
# 1. Tmuxセッションを作成
tmux new -s llama_eval

# 2. 作業ディレクトリに移動
cd /home/okayama/server_transfer_package

# 3. スクリプトを実行
./run_all_datasets_commands.sh

# 4. デタッチ（バックグラウンド化）
# Ctrl+B → D

# 5. 別のターミナルでGPU監視（オプション）
watch -n 1 nvidia-smi

# 6. 再接続して進捗確認
tmux attach -t llama_eval

# 7. 完了後、結果確認
ls -lh results_*/*/evaluation_results/
```

---

## 🎯 推奨ワークフロー

### パターン1: シンプル実行

```bash
# Tmuxセッション作成 & 実行
tmux new -s llama_eval
cd /home/okayama/server_transfer_package
./run_all_datasets_commands.sh
# Ctrl+B → D でデタッチ
```

### パターン2: 監視付き実行

```bash
# ターミナル1: メイン実行
tmux new -s llama_eval
cd /home/okayama/server_transfer_package
./run_all_datasets_commands.sh

# ターミナル2: GPU監視
watch -n 1 nvidia-smi

# ターミナル3: ログ監視
docker logs -f llama-entity-matching-optimized
```

### パターン3: Tmux内で複数ウィンドウ

```bash
# Tmuxセッション作成
tmux new -s llama_eval

# ウィンドウ0: メイン実行
cd /home/okayama/server_transfer_package
./run_all_datasets_commands.sh

# Ctrl+B → C で新規ウィンドウ作成
# ウィンドウ1: GPU監視
watch -n 1 nvidia-smi

# Ctrl+B → C で新規ウィンドウ作成
# ウィンドウ2: ログ監視
docker logs -f llama-entity-matching-optimized

# Ctrl+B → 0-2 でウィンドウ切り替え
# Ctrl+B → D でデタッチ
```

---

## ✅ チェックリスト

実行前に確認：

- [ ] tmuxがインストールされている (`tmux -V`)
- [ ] docker-composeがインストールされている (`docker-compose --version`)
- [ ] docker-compose-optimized.ymlが存在する
- [ ] 入力CSVファイルが存在する
- [ ] ベンチマークYAMLファイルが存在する
- [ ] 出力ディレクトリが書き込み可能

---

## 🔍 トラブルシューティング

### セッションが見つからない

```bash
# セッション一覧を確認
tmux ls

# すべてのセッションを表示
tmux list-sessions
```

### セッションに接続できない

```bash
# セッション名を確認して再接続
tmux ls
tmux attach -t <セッション名>
```

### 実行が途中で止まった場合

```bash
# Tmuxセッションに再接続
tmux attach -t llama_eval

# Docker状態を確認
docker ps
docker logs llama-entity-matching-optimized

# 必要に応じて再起動
docker-compose -f docker-compose-optimized.yml down
# 該当のコマンドを再実行
```

