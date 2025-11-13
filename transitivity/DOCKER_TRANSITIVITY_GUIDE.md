# Docker実行ガイド - 推移律検証

このガイドでは、推移律検証をDockerで実行する方法を説明します。

## 🐳 Docker実行のメリット

1. **環境の一貫性**: Pythonパッケージのインストール不要
2. **GPU利用**: NVIDIA GPUを自動的に利用
3. **並列実行**: 複数データセットを別々のコンテナで同時実行可能
4. **クリーンな環境**: ホストシステムを汚さない

## 🚀 クイックスタート

### 1. 単一データセット実行

```bash
# WDCデータセットで実行
./run_single_dataset_transitivity.sh wdc

# 他のデータセット
./run_single_dataset_transitivity.sh bib
./run_single_dataset_transitivity.sh music
./run_single_dataset_transitivity.sh person
./run_single_dataset_transitivity.sh walmart
```

### 2. 全データセット順次実行

```bash
# tmuxセッション内で実行推奨
tmux new -s transitivity_eval

# 全データセットを順番に実行
./run_all_datasets_transitivity.sh
```

### 3. カスタム実行

```bash
# モデルを変更
MODEL=llama3.1:70b \
CANDIDATES_JSON=results_wdc/run_1k_ite0_wdc/graphs/knn_graph_full_k10.json \
GROUND_TRUTH_YAML=benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml \
DATA_TYPE=wdc_product \
MAX_CONCURRENT=5 \
docker-compose -f docker-compose-transitivity.yml up --build
```

## 📁 ファイル構成

```
server_transfer_package/
├── Dockerfile.transitivity              # Dockerイメージ定義
├── docker-compose-transitivity.yml      # Docker Compose設定
├── docker_run_transitivity.sh           # Docker内実行スクリプト
├── run_single_dataset_transitivity.sh   # 単一データセット実行
├── run_all_datasets_transitivity.sh     # 全データセット実行
├── evaluate_selecting_with_transitivity.py  # メインスクリプト
└── analyze_transitivity_results.py      # 分析スクリプト
```

## ⚙️ 環境変数

### 必須
- `CANDIDATES_JSON`: KNNグラフJSONファイルのパス
- `GROUND_TRUTH_YAML`: 正解データYAMLファイルのパス
- `DATA_TYPE`: データタイプ（bib, music, person, walmart_amazon_product, wdc_product）

### オプション
- `MODEL`: 使用するモデル（デフォルト: llama3.1:8b）
- `MAX_CONCURRENT`: 同時実行数（デフォルト: 5）
- `OLLAMA_NUM_PARALLEL`: Ollama並列処理数（デフォルト: 4）

## 🔧 Docker Compose設定の詳細

### リソース制限

```yaml
deploy:
  resources:
    limits:
      memory: 48G      # 最大メモリ
      cpus: '20.0'     # 最大CPU
    reservations:
      memory: 32G      # 予約メモリ
      cpus: '16.0'     # 予約CPU
```

### GPU設定

```yaml
runtime: nvidia
environment:
  - CUDA_VISIBLE_DEVICES=0,1
  - NVIDIA_VISIBLE_DEVICES=all
```

### ボリュームマウント

```yaml
volumes:
  - .:/app                           # プロジェクト全体
  - ollama_models:/root/.ollama      # モデルの永続化
```

## 📊 実行フロー

```
1. Dockerイメージをビルド
   ├─ Python 3.9環境
   ├─ Ollamaインストール
   └─ 依存パッケージインストール

2. コンテナ起動
   ├─ Ollamaサーバー起動
   ├─ モデルダウンロード（初回のみ）
   └─ 推移律検証評価実行

3. 結果保存
   ├─ JSONL形式で保存
   ├─ 自動分析実行
   └─ 違反ケース抽出

4. コンテナ停止
```

## 📈 実行例

### 例1: WDCデータセットで8bモデル

```bash
./run_single_dataset_transitivity.sh wdc
```

出力:
```
results_wdc/run_1k_ite0_wdc/evaluation_results/
├── transitivity_eval_llama3.1_8b_20251026_123456.jsonl
└── transitivity_eval_llama3.1_8b_20251026_123456_violations.json
```

### 例2: 全データセットで順次実行

```bash
./run_all_datasets_transitivity.sh
```

実行順序:
1. Bib Kyoto
2. Music Leipzig
3. Persons Leipzig
4. Walmart-Amazon
5. WDC

### 例3: 70bモデルでカスタム実行

```bash
MODEL=llama3.1:70b \
MAX_CONCURRENT=3 \
./run_single_dataset_transitivity.sh wdc
```

## 🔍 結果の確認

### コンテナ内での確認

```bash
# コンテナのログを確認
docker logs llama-transitivity-verification

# コンテナに接続
docker exec -it llama-transitivity-verification bash
```

### ホストでの確認

```bash
# 最新の結果ファイルを確認
ls -lt results_wdc/run_1k_ite0_wdc/evaluation_results/transitivity_eval_*.jsonl | head -1

# 分析を実行
python3 analyze_transitivity_results.py \
  results_wdc/run_1k_ite0_wdc/evaluation_results/transitivity_eval_*.jsonl
```

## 💡 パフォーマンスチューニング

### 1. 同時実行数の調整

```bash
# より高速に（メモリ使用量増加）
MAX_CONCURRENT=10 ./run_single_dataset_transitivity.sh wdc

# メモリ節約（実行時間増加）
MAX_CONCURRENT=3 ./run_single_dataset_transitivity.sh wdc
```

### 2. GPUメモリの最適化

```yaml
# docker-compose-transitivity.yml
environment:
  - CUDA_VISIBLE_DEVICES=0      # GPU 1つのみ使用
  - OLLAMA_NUM_PARALLEL=2       # 並列数を減らす
```

### 3. CPUコア数の調整

```yaml
# docker-compose-transitivity.yml
cpuset: "0-11"  # 12コアのみ使用
```

## 🐛 トラブルシューティング

### エラー: "Cannot connect to Docker daemon"

```bash
# Dockerサービスを起動
sudo systemctl start docker

# 現在のユーザーをdockerグループに追加
sudo usermod -aG docker $USER
newgrp docker
```

### エラー: "NVIDIA runtime not found"

```bash
# NVIDIA Container Toolkitをインストール
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | \
  sudo tee /etc/apt/sources.list.d/nvidia-docker.list

sudo apt-get update
sudo apt-get install -y nvidia-container-toolkit
sudo systemctl restart docker
```

### エラー: "Out of memory"

リソース制限を緩和：

```yaml
# docker-compose-transitivity.yml
deploy:
  resources:
    limits:
      memory: 32G  # メモリを減らす
```

または同時実行数を減らす：

```bash
MAX_CONCURRENT=3 ./run_single_dataset_transitivity.sh wdc
```

### モデルのダウンロードが遅い

初回実行時はモデルのダウンロードに時間がかかります（llama3.1:8bは約4.7GB）。

```bash
# 事前にホストでダウンロード
ollama pull llama3.1:8b

# Dockerボリュームを確認
docker volume ls | grep ollama
```

## 🔄 ローカル実行との比較

| 項目 | Docker実行 | ローカル実行 |
|------|-----------|-------------|
| セットアップ | Docker必要 | Python環境必要 |
| パッケージ | 自動インストール | 手動インストール |
| GPU | 自動設定 | 手動設定 |
| 環境汚染 | なし | あり |
| 実行速度 | やや遅い | 速い |
| デバッグ | やや難しい | 容易 |

## 📝 ベストプラクティス

### 1. tmuxセッションで実行

```bash
# 新しいセッションを作成
tmux new -s transitivity_eval

# スクリプト実行
./run_all_datasets_transitivity.sh

# デタッチ: Ctrl+b, d
# 再接続: tmux attach -t transitivity_eval
```

### 2. ログの保存

```bash
# 標準出力とエラーをファイルに保存
./run_all_datasets_transitivity.sh 2>&1 | tee transitivity_eval.log
```

### 3. 並列実行（複数データセット）

```bash
# ターミナル1
MODEL=llama3.1:8b ./run_single_dataset_transitivity.sh wdc

# ターミナル2（別のポートを使用）
# 注意: ポート競合を避けるため、docker-compose.ymlを複製して編集
```

### 4. 定期的なキャッシュバックアップ

```bash
# キャッシュファイルをバックアップ
cp llm_evaluation_cache_transitivity.pkl \
   llm_evaluation_cache_transitivity_backup_$(date +%Y%m%d).pkl
```

## 🆚 通常のSelecting戦略との使い分け

### 推移律検証版を使う場合
- 偽陽性を徹底的に削減したい
- LLMの判断過程を詳細に分析したい
- データの品質を評価したい
- 論文用の詳細なデータが必要

### 通常版を使う場合
- 高速に評価したい
- 大量のデータセットを処理
- 一次判定の精度が十分高い
- 簡易的な比較が目的

## 📚 関連ドキュメント

- **詳細ガイド**: `TRANSITIVITY_GUIDE.md`
- **クイックスタート**: `TRANSITIVITY_QUICKSTART.md`
- **通常版ガイド**: `SELECTING_STRATEGY_GUIDE.md`
- **Docker通常版**: `docker-compose-selecting.yml`

---

**準備完了！Dockerで実行してみましょう！** 🐳
































