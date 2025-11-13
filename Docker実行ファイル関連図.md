# Docker実行ファイル関連図

## 📊 実行フロー全体像

```
ユーザー実行
    ↓
[run_all_datasets_commands.sh] ← 今回作成したスクリプト
    ↓
[docker-compose-optimized.yml] ← Docker Compose設定
    ↓
[Dockerfile-optimized] ← Dockerイメージビルド
    ↓
[docker_run_optimized.sh] ← コンテナ内実行スクリプト
    ↓
[test_llama_evaluation_clean.py] ← メイン評価スクリプト
    ↓
結果出力 (evaluation_results/)
```

---

## 📁 関連ファイル一覧

### 1. 実行トリガースクリプト（ユーザーが実行）

#### `run_all_datasets_commands.sh` ★今回作成
- **役割**: 4つのデータセットを順番に実行
- **実行方法**: `./run_all_datasets_commands.sh`
- **内容**: 
  - Bib Kyoto
  - Music Leipzig
  - Persons Leipzig
  - Walmart-Amazon
- **実行するコマンド**: `docker-compose -f docker-compose-optimized.yml up --build`

#### `docker-compose-run-tmux.sh`
- **役割**: 単一データセット用のTmux実行スクリプト（既存）
- **実行方法**: 環境変数を設定して実行
- **使用例**:
  ```bash
  MODEL_NAME=llama3.1:8b \
  PAIRS_CSV=... \
  GROUND_TRUTH_YAML=... \
  OUTPUT_DIR=... \
  ./docker-compose-run-tmux.sh
  ```

---

### 2. Docker Compose設定

#### `docker-compose-optimized.yml` ★メイン設定ファイル
- **役割**: Dockerコンテナの設定と環境変数の定義
- **主な設定**:
  - **ビルド**: `build: .` → `Dockerfile-optimized`を使用
  - **環境変数**:
    - `MODEL_NAME`: 使用するLlamaモデル（デフォルト: llama3.1）
    - `PAIRS_CSV`: 評価ペアのCSVファイルパス
    - `GROUND_TRUTH_YAML`: 正解データのYAMLファイルパス
    - `OUTPUT_DIR`: 結果出力ディレクトリ
    - `MAX_CONCURRENT`: 同時実行数（デフォルト: 8）
    - `OLLAMA_NUM_PARALLEL`: Ollama並列処理数（デフォルト: 6）
    - `LIMIT_PAIRS`: 評価ペア数制限（指定なし=全ペア）
  - **GPU設定**:
    - `CUDA_VISIBLE_DEVICES=0,1`: デュアルGPU使用
    - `runtime: nvidia`: NVIDIA GPU使用
  - **リソース制限**:
    - メモリ: 48GB上限、32GB予約
    - CPU: 20コア上限、16コア予約
  - **ボリュームマウント**:
    - `.:/app`: プロジェクト全体をマウント
  - **ポート**: `11434:11434` (Ollama API)

---

### 3. Dockerイメージビルド

#### `Dockerfile-optimized` ★実際に使用されるDockerfile
- **役割**: 高性能マシン用の最適化されたDockerイメージを構築
- **ベースイメージ**: `python:3.10-slim`
- **インストール内容**:
  1. システムパッケージ
     - Python 3.10
     - curl, wget, git
     - build-essential, cmake
     - OpenBLAS, LAPACK（数値計算高速化）
     - htop, nvtop（監視ツール）
  2. Ollama（LLMサーバー）
  3. Pythonパッケージ（`requirements.txt`）
     - faiss-gpu（GPU対応版）
     - PyTorch（GPU対応版）
  4. アプリケーションファイル
     - `test_llama_evaluation_clean.py`
     - `benchmark/` ディレクトリ
     - `results_wdc/` ディレクトリ
  5. 実行スクリプト
     - `docker_run_optimized.sh`
- **環境変数設定**:
  - GPU設定: `CUDA_VISIBLE_DEVICES=0,1`
  - OpenMP設定: `OMP_NUM_THREADS=12`
  - PyTorch設定: `PYTORCH_CUDA_ALLOC_CONF=max_split_size_mb:512`
- **デフォルトコマンド**: `./docker_run_optimized.sh`

#### `Dockerfile` （旧版・参考用）
- **役割**: シンプルなDockerfile（最適化前）
- **使用状況**: 現在は使用されていない

---

### 4. コンテナ内実行スクリプト

#### `docker_run_optimized.sh` ★コンテナ起動時に実行
- **役割**: コンテナ内でOllamaサーバーを起動し、評価スクリプトを実行
- **実行フロー**:
  1. **環境変数設定**
     - `LIMIT_PAIRS`, `MAX_CONCURRENT`, `OUTPUT_DIR`
     - GPU設定、CPU最適化設定
  2. **システム情報表示**
     - CPU、メモリ、GPU情報
  3. **ディレクトリ準備**
     - 出力ディレクトリの作成
     - 権限確認
  4. **入力ファイル確認**
     - YAMLファイル、CSVファイルの存在確認
  5. **Ollamaサーバー起動**
     - バックグラウンドで起動
     - 起動待機（最大60秒）
  6. **Llamaモデル確認/ダウンロード**
     - モデルが存在しない場合はダウンロード
     - モデルの事前読み込み
  7. **評価スクリプト実行**
     - `python3 test_llama_evaluation_clean.py`
     - 引数: `--pairs_csv`, `--ground_truth_yaml`, `--model`, `--limit_pairs`, `--max_concurrent`, `--ollama_url`, `--output_dir`
  8. **結果確認**
     - 実行後のディレクトリ状態表示
     - GPU使用状況確認
  9. **クリーンアップ**
     - Ollamaサーバー停止

---

### 5. メイン評価スクリプト

#### `test_llama_evaluation_clean.py` ★実際の評価処理
- **役割**: Llamaを使用したエンティティマッチング評価
- **言語**: Python 3
- **主な機能**:
  1. **データ読み込み**
     - YAMLファイルから製品データと正解クラスタ情報を読み込み
     - CSVファイルから評価ペアを読み込み
  2. **LLM評価**
     - Ollama APIを使用してLlamaモデルに問い合わせ
     - 非同期処理（`asyncio`, `aiohttp`）で高速化
     - セマフォで同時実行数を制御
  3. **プロンプト生成**
     - システムプロンプト: 製品マッチング判定の指示
     - ユーザープロンプト: 2つの製品情報を提示
  4. **レスポンスパース**
     - "Answer: Yes/No"の抽出
     - "Confidence Score: 0.0-1.0"の抽出
  5. **キャッシュ機能**
     - 評価結果をpickleファイルに保存
     - 同じペアの再評価を回避
  6. **評価指標計算**
     - 混合行列（TP, FP, TN, FN）
     - 適合率、再現率、F1スコア
  7. **結果出力**
     - 詳細結果CSV: `llama_eval_{model}_{timestamp}_details.csv`
     - パフォーマンスレポート: `llama_eval_{model}_{timestamp}_report.txt`
- **コマンドライン引数**:
  - `--pairs_csv`: 評価ペアのCSVファイルパス（必須）
  - `--ground_truth_yaml`: 正解データのYAMLファイルパス（必須）
  - `--model`: 使用するLlamaモデル名（デフォルト: llama3.1）
  - `--ollama_url`: Ollama サーバーのURL（デフォルト: http://localhost:11434）
  - `--max_concurrent`: 最大同時リクエスト数（デフォルト: 5）
  - `--limit_pairs`: 評価ペアの数を制限（デフォルト: None=全ペア）
  - `--output_dir`: 結果ファイルの出力ディレクトリ（デフォルト: results_wdc/run_1k_wdc/evaluation_results）

---

### 6. 依存関係ファイル

#### `requirements.txt` ★Pythonパッケージ一覧
- **役割**: Pythonの依存パッケージを定義
- **主なパッケージ**:
  - **データ処理**: numpy, pandas, pyyaml
  - **機械学習**: scikit-learn, faiss-cpu (→ faiss-gpuに置き換え)
  - **OpenAI API**: openai
  - **グラフ処理**: networkx
  - **ユーティリティ**: tqdm, thefuzz, python-levenshtein
  - **HTTP通信**: aiohttp（Ollama用）
  - **PyTorch**: torch, torchvision, torchaudio（GPU対応版に置き換え）
  - **その他**: matplotlib, seaborn, jupyter, pytest

---

## 🔄 実行フロー詳細

### パターン1: 全データセット順次実行（推奨）

```bash
# Tmuxセッション作成
tmux new -s llama_eval

# 作業ディレクトリに移動
cd /home/okayama/server_transfer_package

# 全データセット実行
./run_all_datasets_commands.sh

# デタッチ
# Ctrl+B → D
```

**内部処理**:
1. `run_all_datasets_commands.sh`が各データセットの環境変数を設定
2. `docker-compose -f docker-compose-optimized.yml up --build`を実行
3. Docker Composeが`docker-compose-optimized.yml`を読み込み
4. `Dockerfile-optimized`を使用してイメージをビルド
5. コンテナ起動時に`docker_run_optimized.sh`が実行される
6. `docker_run_optimized.sh`がOllamaサーバーを起動
7. `test_llama_evaluation_clean.py`が評価を実行
8. 結果が`OUTPUT_DIR`に保存される
9. 次のデータセットへ（1-8を繰り返し）

### パターン2: 単一データセット実行

```bash
# Tmuxセッション作成
tmux new -s llama_eval

# 作業ディレクトリに移動
cd /home/okayama/server_transfer_package

# 環境変数を設定して実行
MODEL_NAME=llama3.1:8b \
PAIRS_CSV=results_bibkyoto/run_1k_ite0_kyoto/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv \
GROUND_TRUTH_YAML=benchmark/bib_kyoto_20241024/1k/record.yml \
OUTPUT_DIR=results_bibkyoto/run_1k_ite0_kyoto/evaluation_results \
MAX_CONCURRENT=8 \
OLLAMA_NUM_PARALLEL=6 \
docker-compose -f docker-compose-optimized.yml up --build
```

---

## 📊 環境変数の流れ

```
ユーザー設定（シェル）
    ↓
docker-compose-optimized.yml（環境変数として渡す）
    ↓
Dockerコンテナ内の環境変数
    ↓
docker_run_optimized.sh（読み込み・デフォルト値設定）
    ↓
test_llama_evaluation_clean.py（コマンドライン引数として渡す）
```

### 主な環境変数

| 環境変数 | デフォルト値 | 説明 |
|---------|------------|------|
| `MODEL_NAME` | `llama3.1` | 使用するLlamaモデル |
| `PAIRS_CSV` | `results_wdc/.../candidate_pairs_from_test_subset_1_k10.csv` | 評価ペアCSV |
| `GROUND_TRUTH_YAML` | `benchmark/product_wdc/.../test_subset_1.yml` | 正解データYAML |
| `OUTPUT_DIR` | `results_wdc/run_1k_wdc/evaluation_results` | 結果出力先 |
| `MAX_CONCURRENT` | `8` | 同時実行数 |
| `OLLAMA_NUM_PARALLEL` | `6` | Ollama並列処理数 |
| `LIMIT_PAIRS` | なし（全ペア） | 評価ペア数制限 |
| `CUDA_VISIBLE_DEVICES` | `0,1` | 使用するGPU |
| `OMP_NUM_THREADS` | `12` | OpenMP並列数 |

---

## 📁 ディレクトリ構造

```
/home/okayama/server_transfer_package/
├── docker-compose-optimized.yml    # Docker Compose設定
├── Dockerfile-optimized            # Dockerイメージ定義
├── docker_run_optimized.sh         # コンテナ内実行スクリプト
├── test_llama_evaluation_clean.py  # メイン評価スクリプト
├── requirements.txt                # Python依存パッケージ
├── run_all_datasets_commands.sh    # 全データセット実行スクリプト
├── tmux_manual_guide.md            # Tmux使用ガイド
│
├── benchmark/                      # ベンチマークデータ
│   ├── bib_kyoto_20241024/
│   ├── music_lepizig_20241024/
│   ├── persons_lepizig_20241024/
│   └── product_walmart_amazon/
│
└── results_*/                      # 結果ディレクトリ
    ├── results_bibkyoto/
    │   └── run_1k_ite0_kyoto/
    │       ├── llm_evaluation_pairs/
    │       │   └── candidate_pairs_from_record_k10.csv
    │       └── evaluation_results/    # ← 結果出力先
    │           ├── llama_eval_*_details.csv
    │           └── llama_eval_*_report.txt
    ├── results_music/
    ├── results_person/
    └── results_walmart-amazon/
```

---

## 🔍 トラブルシューティング

### 問題: 結果ファイルが生成されない

**確認ポイント**:
1. `OUTPUT_DIR`の権限
   ```bash
   ls -la results_bibkyoto/run_1k_ite0_kyoto/evaluation_results/
   ```
2. Dockerボリュームマウント
   - `docker-compose-optimized.yml`の`volumes`設定を確認
3. `test_llama_evaluation_clean.py`のログ
   - エラーメッセージを確認

### 問題: Ollamaサーバーが起動しない

**確認ポイント**:
1. GPU使用可能か
   ```bash
   nvidia-smi
   ```
2. Ollamaのインストール
   ```bash
   docker exec -it llama-entity-matching-optimized ollama list
   ```
3. ポート11434が使用可能か
   ```bash
   netstat -tuln | grep 11434
   ```

### 問題: メモリ不足

**対処法**:
1. `MAX_CONCURRENT`を減らす
   ```bash
   MAX_CONCURRENT=4 docker-compose -f docker-compose-optimized.yml up --build
   ```
2. `docker-compose-optimized.yml`のメモリ制限を調整
   ```yaml
   limits:
     memory: 32G  # 48Gから削減
   ```

---

## 📝 まとめ

### 実行に必要な主要ファイル

1. **`docker-compose-optimized.yml`** - Docker設定
2. **`Dockerfile-optimized`** - イメージ定義
3. **`docker_run_optimized.sh`** - コンテナ内実行
4. **`test_llama_evaluation_clean.py`** - 評価スクリプト
5. **`requirements.txt`** - Python依存関係
6. **`run_all_datasets_commands.sh`** - 全データセット実行

### 実行コマンド（クイックリファレンス）

```bash
# Tmuxセッション作成
tmux new -s llama_eval

# 全データセット実行
cd /home/okayama/server_transfer_package
./run_all_datasets_commands.sh

# デタッチ
# Ctrl+B → D

# 再接続
tmux attach -t llama_eval
```

### 結果確認

```bash
# 結果ディレクトリ確認
ls -lh results_bibkyoto/run_1k_ite0_kyoto/evaluation_results/
ls -lh results_music/run_1k_ite0_music/evaluation_results/
ls -lh results_person/run_1k_ite0_person/evaluation_results/
ls -lh results_walmart-amazon/run_1k_ite0_walmart-amazon/evaluation_results/

# レポート確認
cat results_bibkyoto/run_1k_ite0_kyoto/evaluation_results/llama_eval_*_report.txt
```





































