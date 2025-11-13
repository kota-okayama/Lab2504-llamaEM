# Selecting戦略 クイックスタートガイド

このガイドでは、Selecting戦略を最速で実行する方法を説明します。

## 🚀 5分でスタート

### 1. セットアップ確認

```bash
cd /home/okayama/server_transfer_package
./test_selecting_setup.sh
```

### 2. 必要なパッケージをインストール（ローカル実行の場合のみ）

```bash
pip install aiohttp pyyaml scikit-learn networkx tqdm pandas
```

**注意**: Docker実行の場合は不要です（コンテナ内で自動インストール）

### 3. 実行方法を選択

#### オプションA: Docker実行（推奨）

```bash
# 単一データセット実行
./run_single_dataset_selecting.sh wdc

# 全データセット実行
./run_all_datasets_selecting.sh
```

#### オプションB: ローカル実行

```bash
# Ollamaサーバー起動
ollama serve &

# モデルダウンロード（初回のみ）
ollama pull llama3.1:8b
ollama pull llama3.1:70b

# 実行
python3 evaluate_finetuning_performance_async_selecting.py \
  --candidates_json results_wdc/run_1k_ite0_wdc/graphs/knn_graph_full_k10.json \
  --ground_truth_yaml benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml \
  --data_type wdc_product \
  --model_before_ft llama3.1:8b \
  --model_after_ft llama3.1:70b \
  --max_concurrent 5
```

## 📊 結果の確認

```bash
# レポートファイルを確認
cat results_wdc/run_1k_ite0_wdc/evaluation_results/eval_async_*_report.txt

# 生成されたクラスタを確認
ls -lh results_wdc/run_1k_ite0_wdc/evaluation_results/
```

## 🎯 データセット別実行

```bash
# Bib Kyoto
./run_single_dataset_selecting.sh bib

# Music Leipzig
./run_single_dataset_selecting.sh music

# Persons Leipzig
./run_single_dataset_selecting.sh person

# Walmart-Amazon
./run_single_dataset_selecting.sh walmart

# WDC
./run_single_dataset_selecting.sh wdc
```

## ⚙️ カスタマイズ

### 同時実行数を変更

```bash
MAX_CONCURRENT=10 ./run_single_dataset_selecting.sh wdc
```

### 異なるモデルで比較

```bash
MODEL_BEFORE=llama3.1:8b \
MODEL_AFTER=llama3.2:3b \
./run_single_dataset_selecting.sh wdc
```

## 🔍 トラブルシューティング

### エラー: "No module named 'aiohttp'"

```bash
pip install aiohttp
```

### エラー: "Ollama API Error"

Dockerを使用している場合は問題ありません（コンテナ内でOllamaが起動）。
ローカル実行の場合：

```bash
ollama serve &
```

### メモリ不足

```bash
MAX_CONCURRENT=3 ./run_single_dataset_selecting.sh wdc
```

## 📝 ファイル構成

```
server_transfer_package/
├── evaluate_finetuning_performance_async_selecting.py  # メインスクリプト
├── Dockerfile.selecting                                 # Docker設定
├── docker-compose-selecting.yml                         # Docker Compose設定
├── docker_run_selecting.sh                              # Docker内実行スクリプト
├── run_all_datasets_selecting.sh                        # 全データセット実行
├── run_single_dataset_selecting.sh                      # 単一データセット実行
├── test_selecting_setup.sh                              # セットアップテスト
├── SELECTING_STRATEGY_GUIDE.md                          # 詳細ガイド
└── QUICKSTART_SELECTING.md                              # このファイル
```

## 🆚 Pairwise戦略との違い

| 項目 | Pairwise | Selecting |
|------|----------|-----------|
| 入力ファイル | CSV（ペアリスト） | JSON（KNNグラフ） |
| プロンプト | Yes/No判定 | 番号選択 |
| 実行スクリプト | `run_all_datasets_commands.sh` | `run_all_datasets_selecting.sh` |
| Docker設定 | `docker-compose-optimized.yml` | `docker-compose-selecting.yml` |

## 📚 詳細情報

詳しい情報は以下を参照してください：

- **詳細ガイド**: `SELECTING_STRATEGY_GUIDE.md`
- **元のスクリプト**: `evaluate_finetuning_performance_async_selecting.py`
- **Pairwise戦略**: `run_all_datasets_commands.sh`

## 💡 ヒント

1. **初回実行**: モデルダウンロードに時間がかかります（llama3.1:70bは約40GB）
2. **キャッシュ**: 再実行時はキャッシュが利用され高速化されます
3. **tmux使用**: 長時間実行の場合はtmuxセッション内で実行を推奨
4. **並列実行**: 複数データセットを同時実行する場合は別々のtmuxセッションで

## 🎉 完了後

結果は各データセットの`evaluation_results/`ディレクトリに保存されます：

```
results_<dataset>/run_1k_ite0_<dataset>/evaluation_results/
├── eval_async_knn_graph_full_k10_before-llama3.1_8b_after-llama3.1_70b_report.txt
├── eval_async_knn_graph_full_k10_before-llama3.1_8b_after-llama3.1_70b_clusters_before.json
└── eval_async_knn_graph_full_k10_before-llama3.1_8b_after-llama3.1_70b_clusters_after.json
```

---

**質問やサポートが必要な場合は、`SELECTING_STRATEGY_GUIDE.md`を参照してください。**


































