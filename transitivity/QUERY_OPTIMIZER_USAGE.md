# クエリオプティマイザー使用ガイド

## 概要

エンティティマッチングのクエリオプティマイザーは、Selecting戦略の結果から推移律矛盾を検出し、
3レコード同時比較を使って適応的に修正します。

## Docker実行の流れ

1. **Dockerイメージのビルド**（初回のみ）
2. **コンテナの起動と実行**
3. **結果の確認**

## 実行方法

### 1. 基本的な実行（デフォルト設定）

```bash
# ビルドと実行を同時に行う
docker-compose -f docker-compose-optimizer.yml up --build

# または、分けて実行
docker-compose -f docker-compose-optimizer.yml build
docker-compose -f docker-compose-optimizer.yml up
```

### 2. カスタム設定での実行

環境変数を設定して実行：

```bash
# テスト実行（50件の矛盾のみ修正）
MAX_CORRECTIONS=50 \
MODEL=llama3.1:8b \
DATA_TYPE=music \
SELECTING_RESULTS=results_music/run_1k_ite0_music/evaluation_results/transitivity_eval_llama3.1_8b_20251028_034205.jsonl \
KNN_GRAPH=results_music/run_1k_ite0_music/graphs/knn_graph_full_k10.json \
GROUND_TRUTH_YAML=benchmark/music_lepizig_20241024/1k/record.yml \
docker-compose -f docker-compose-optimizer.yml up --build

# 本番実行（全件修正、MAX_CORRECTIONSを指定しない）
MODEL=llama3.1:8b \
DATA_TYPE=music \
SELECTING_RESULTS=results_music/run_1k_ite0_music/evaluation_results/transitivity_eval_llama3.1_8b_20251028_034205.jsonl \
KNN_GRAPH=results_music/run_1k_ite0_music/graphs/knn_graph_full_k10.json \
GROUND_TRUTH_YAML=benchmark/music_lepizig_20241024/1k/record.yml \
docker-compose -f docker-compose-optimizer.yml up
```

### 3. バックグラウンド実行

```bash
# デタッチモードで実行
docker-compose -f docker-compose-optimizer.yml up -d

# ログをフォロー
docker-compose -f docker-compose-optimizer.yml logs -f

# 実行状況確認
docker ps | grep query-optimizer

# 停止
docker-compose -f docker-compose-optimizer.yml down
```

## 出力ファイル

実行後、`optimization_results/`ディレクトリに以下のファイルが生成されます：

1. **レポートファイル** (`query_optimizer_llama3.1_8b_YYYYMMDD_HHMMSS_report.txt`)
   - コスト比較（ベースライン vs 最適化戦略）
   - 精度評価（修正前 vs 修正後）
   - 推移律矛盾の統計
   - 改善度の詳細

2. **最終グラフ** (`query_optimizer_llama3.1_8b_YYYYMMDD_HHMMSS_final_graph.json`)
   - 推移律矛盾が解消されたポジティブペアのリスト
   - ペア数、レコード数などのメタデータ

3. **修正詳細** (`query_optimizer_llama3.1_8b_YYYYMMDD_HHMMSS_corrections.jsonl`)
   - 各矛盾の修正過程の詳細
   - 3レコード同時比較の結果

## トラブルシューティング

### 何も生成されない場合

1. **ログを確認**:
```bash
docker-compose -f docker-compose-optimizer.yml logs
```

2. **コンテナの状態を確認**:
```bash
docker ps -a | grep query-optimizer
```

3. **エラーで停止した場合**:
```bash
# コンテナを削除して再実行
docker-compose -f docker-compose-optimizer.yml down
docker-compose -f docker-compose-optimizer.yml up --build
```

### OllamaがGPUを認識しない場合

```bash
# Docker内でGPUが使えるか確認
docker run --rm --runtime=nvidia nvidia/cuda:11.0-base nvidia-smi
```

### メモリ不足エラー

`docker-compose-optimizer.yml`のメモリ制限を調整：
```yaml
resources:
  limits:
    memory: 32G  # 値を下げる
```

## パフォーマンスチューニング

### 並列度の調整

```bash
# 同時リクエスト数を増やす（GPUメモリに余裕がある場合）
MAX_CONCURRENT=10 docker-compose -f docker-compose-optimizer.yml up
```

### モデルの変更

```bash
# より大きなモデルを使用（精度向上）
MODEL=llama3.1:70b docker-compose -f docker-compose-optimizer.yml up

# より小さなモデルを使用（速度向上）
MODEL=llama3.1:8b docker-compose -f docker-compose-optimizer.yml up
```

## 推定実行時間

- **テスト実行（50件矛盾）**: 約5-10分
- **本番実行（全件）**: データセットサイズによる
  - 1000レコード、100矛盾: 約20-30分
  - 1000レコード、500矛盾: 約2-3時間

## データセット別の設定例

### WDC Product

```bash
DATA_TYPE=wdc_product \
SELECTING_RESULTS=results_wdc/run_1k_ite0_wdc/evaluation_results/transitivity_eval_*.jsonl \
KNN_GRAPH=results_wdc/run_1k_ite0_wdc/graphs/knn_graph_full_k10.json \
GROUND_TRUTH_YAML=benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml \
docker-compose -f docker-compose-optimizer.yml up
```

### Person

```bash
DATA_TYPE=person \
SELECTING_RESULTS=results_person/run_1k_ite0_person/evaluation_results/transitivity_eval_*.jsonl \
KNN_GRAPH=results_person/run_1k_ite0_person/graphs/knn_graph_full_k10.json \
GROUND_TRUTH_YAML=benchmark/persons_lepizig_20241024/1k/record.yml \
docker-compose -f docker-compose-optimizer.yml up
```

## ローカル実行（Dockerなし）

環境が汚染されることを避けたい場合はDockerを推奨しますが、
ローカルでも実行可能です：

```bash
# 依存関係インストール
pip3 install -r requirements.txt

# Ollamaサーバーが別途起動している前提
python3 query_optimizer.py \
  --selecting-results results_music/run_1k_ite0_music/evaluation_results/transitivity_eval_llama3.1_8b_20251028_034205.jsonl \
  --knn-graph results_music/run_1k_ite0_music/graphs/knn_graph_full_k10.json \
  --ground-truth-yaml benchmark/music_lepizig_20241024/1k/record.yml \
  --data-type music \
  --model llama3.1:8b \
  --ollama-url http://localhost:11434 \
  --output-dir optimization_results \
  --max-concurrent 5
```















