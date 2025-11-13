# Selecting戦略 実行ガイド

このガイドでは、`evaluate_finetuning_performance_async_selecting.py`をDockerで実行する方法を説明します。

## 概要

Selecting戦略は、KNNグラフから候補リストを取得し、LLMに「どの候補が同一エンティティか」を選択させる評価方法です。

### 主な特徴

- **英語プロンプト使用**: すべてのデータタイプで統一された英語プロンプト
- **Entity統一**: データタイプに関わらず「entity」という用語を使用
- **Ollama対応**: Llama 3.1モデルを使用（8b、70bなど）
- **非同期処理**: 高速な並列評価

## 必要なファイル

以下のファイルが作成されています：

1. **Dockerfile.selecting** - Selecting戦略用Dockerイメージ
2. **docker-compose-selecting.yml** - Docker Compose設定
3. **docker_run_selecting.sh** - Docker内実行スクリプト
4. **run_all_datasets_selecting.sh** - 全データセット順次実行
5. **run_single_dataset_selecting.sh** - 単一データセット実行

## 前提条件

### 必要なPythonパッケージ

`requirements.txt`に以下が含まれていることを確認してください：

```
aiohttp
asyncio
pyyaml
scikit-learn
networkx
tqdm
pandas
```

### 必要なデータ

各データセットに以下のファイルが必要です：

- **KNNグラフJSON**: `results_*/run_*/graphs/knn_graph_full_k10.json`
- **正解データYAML**: `benchmark/*/record.yml` または `test_subset_1.yml`

## 使用方法

### 1. 全データセット順次実行

```bash
# tmuxセッション内で実行推奨
tmux new -s selecting_eval

# 全データセットを順番に実行
./run_all_datasets_selecting.sh
```

実行されるデータセット：
1. Bib Kyoto
2. Music Leipzig
3. Persons Leipzig
4. Walmart-Amazon
5. WDC

### 2. 単一データセット実行

```bash
# WDCデータセットのみ実行
./run_single_dataset_selecting.sh wdc

# Bib Kyotoデータセットのみ実行
./run_single_dataset_selecting.sh bib

# その他のオプション: music, person, walmart
```

### 3. カスタム実行

環境変数を指定して実行：

```bash
MODEL_BEFORE=llama3.1:8b \
MODEL_AFTER=llama3.1:70b \
CANDIDATES_JSON=results_wdc/run_1k_ite0_wdc/graphs/knn_graph_full_k10.json \
GROUND_TRUTH_YAML=benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml \
DATA_TYPE=wdc_product \
MAX_CONCURRENT=5 \
docker-compose -f docker-compose-selecting.yml up --build
```

### 4. ローカル実行（Dockerなし）

```bash
# Ollamaサーバーが起動していることを確認
ollama serve &

# モデルをダウンロード（初回のみ）
ollama pull llama3.1:8b
ollama pull llama3.1:70b

# スクリプト実行
python3 evaluate_finetuning_performance_async_selecting.py \
  --candidates_json results_wdc/run_1k_ite0_wdc/graphs/knn_graph_full_k10.json \
  --ground_truth_yaml benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml \
  --data_type wdc_product \
  --model_before_ft llama3.1:8b \
  --model_after_ft llama3.1:70b \
  --ollama_url http://localhost:11434 \
  --max_concurrent 5
```

## 環境変数

### 必須

- `CANDIDATES_JSON`: KNNグラフJSONファイルのパス
- `GROUND_TRUTH_YAML`: 正解データYAMLファイルのパス
- `DATA_TYPE`: データタイプ（bib, music, person, walmart_amazon_product, wdc_product）

### オプション

- `MODEL_BEFORE`: ベースラインモデル（デフォルト: llama3.1:8b）
- `MODEL_AFTER`: 比較モデル（デフォルト: llama3.1:70b）
- `MAX_CONCURRENT`: 同時実行数（デフォルト: 5）
- `OLLAMA_NUM_PARALLEL`: Ollama並列処理数（デフォルト: 4）

## 出力ファイル

結果は各データセットの`evaluation_results/`ディレクトリに保存されます：

```
results_<dataset>/run_1k_ite0_<dataset>/evaluation_results/
├── eval_async_knn_graph_full_k10_before-<model>_after-<model>_report.txt
├── eval_async_knn_graph_full_k10_before-<model>_after-<model>_clusters_before.json
└── eval_async_knn_graph_full_k10_before-<model>_after-<model>_clusters_after.json
```

### レポート内容

- **Selecting戦略評価**: アンカーごとの選択精度
- **KNNペア評価**: 各(アンカー, 候補)ペアの評価
- **クラスタリング評価**: ARI, NMI, V-measure
- **全ペア推論評価**: 全レコード間の推論精度

## パフォーマンス調整

### 同時実行数の調整

```bash
# より高速に実行（メモリ使用量増加）
MAX_CONCURRENT=10 ./run_single_dataset_selecting.sh wdc

# メモリ節約（実行時間増加）
MAX_CONCURRENT=3 ./run_single_dataset_selecting.sh wdc
```

### モデルの変更

```bash
# 異なるモデルで比較
MODEL_BEFORE=llama3.1:8b \
MODEL_AFTER=llama3.2:3b \
./run_single_dataset_selecting.sh wdc
```

## トラブルシューティング

### エラー: "No module named 'aiohttp'"

```bash
pip install aiohttp
```

### エラー: "Ollama API Error"

Ollamaサーバーが起動しているか確認：

```bash
curl http://localhost:11434/api/tags
```

### メモリ不足エラー

`MAX_CONCURRENT`を減らす：

```bash
MAX_CONCURRENT=3 ./run_single_dataset_selecting.sh wdc
```

### Docker実行時のエラー

コンテナのログを確認：

```bash
docker logs llama-selecting-strategy
```

## 実行時間の目安

| データセット | レコード数 | 推定時間（8b vs 70b） |
|------------|-----------|---------------------|
| Bib Kyoto | 1,000 | 2-4時間 |
| Music Leipzig | 1,000 | 2-4時間 |
| Persons Leipzig | 1,000 | 2-4時間 |
| Walmart-Amazon | 1,000 | 2-4時間 |
| WDC | 1,000 | 2-4時間 |

※ 実行時間はハードウェア、ネットワーク、キャッシュ状態により変動します。

## キャッシュ機能

評価結果は`llm_evaluation_cache.pkl`にキャッシュされます。
再実行時はキャッシュが利用され、高速化されます。

キャッシュをクリアする場合：

```bash
rm llm_evaluation_cache.pkl
```

## 比較: Pairwise vs Selecting

| 項目 | Pairwise | Selecting |
|------|----------|-----------|
| 入力 | CSVペアリスト | KNNグラフJSON |
| 評価単位 | ペアごと | アンカーごと |
| プロンプト | Yes/No判定 | 番号選択 |
| 実行スクリプト | `test_llama_evaluation_clean.py` | `evaluate_finetuning_performance_async_selecting.py` |
| Docker設定 | `docker-compose-optimized.yml` | `docker-compose-selecting.yml` |

## 関連ファイル

- `evaluate_finetuning_performance_async_selecting.py` - メインスクリプト
- `test_llama_evaluation_clean.py` - Pairwise戦略スクリプト
- `run_all_datasets_commands.sh` - Pairwise戦略用実行スクリプト
- `run_all_datasets_selecting.sh` - Selecting戦略用実行スクリプト

## サポート

問題が発生した場合は、以下を確認してください：

1. Ollamaサーバーが起動しているか
2. 必要なモデルがダウンロードされているか（`ollama list`）
3. 入力ファイルが存在するか
4. 十分なメモリとディスク容量があるか

---

**注意**: 初回実行時はモデルのダウンロードに時間がかかります（llama3.1:70bは約40GB）。


































