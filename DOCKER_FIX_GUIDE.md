# Docker結果ファイル保存問題の修正ガイド

## 🔍 問題の原因

Dockerで実行した際に結果ファイルが保存されない問題の原因は以下の通りです：

1. **ボリュームマウントの不一致**: スクリプトが保存しようとするパスとDockerのマウントポイントが一致していない
2. **権限の問題**: コンテナ内でのファイル作成権限が不適切
3. **パスの相違**: Docker環境とローカル環境でのパス構造の違い

## 🛠️ 修正内容

### 1. Docker対応版スクリプト (`test_llama_docker_fixed.py`)

- Docker環境を自動検出
- 複数の出力ディレクトリを試行
- 詳細なデバッグ情報を表示

### 2. 修正版実行スクリプト (`docker_run_fixed.sh`)

- 出力ディレクトリの事前作成
- 権限確認とデバッグ情報
- 実行前後のファイル状態確認
- 結果ファイルの自動コピー

### 3. Docker設定の修正

- `docker-compose.yml`: 追加のボリュームマウント
- `Dockerfile`: 修正版スクリプトの追加

## 🚀 使用方法

### 方法1: Docker Composeを使用

```bash
cd /Users/kasiwamochi/Document/Lab2501/server_transfer_package
docker-compose up --build
```

### 方法2: 直接Dockerコマンドを使用

```bash
cd /Users/kasiwamochi/Document/Lab2501/server_transfer_package

# イメージのビルド
docker build -t llama-evaluation-fixed .

# コンテナの実行
docker run -it --rm \
  -v "$(pwd)/results:/app/results_wdc/run_1k_wdc/evaluation_results" \
  -v "$(pwd)/cache:/app/cache" \
  -v "$(pwd):/app/host_output" \
  llama-evaluation-fixed
```

## 📁 結果ファイルの保存場所

修正後、結果ファイルは以下の場所に保存されます：

### ホスト側（Docker外）
```
/Users/kasiwamochi/Document/Lab2501/server_transfer_package/
├── results/                    # メインの結果ディレクトリ
│   ├── docker_llama_eval_*_details.csv
│   └── docker_llama_eval_*_report.txt
└── cache/                      # キャッシュディレクトリ
    └── llama_evaluation_cache.pkl
```

### コンテナ内
```
/app/
├── results_wdc/run_1k_wdc/evaluation_results/  # メインの出力先
├── results/                                    # フォールバック1
├── host_output/results/                        # ホスト側出力
└── cache/                                      # キャッシュ
```

## 🔍 デバッグ方法

### 1. 実行ログの確認

Docker実行時に以下の情報が表示されます：
- Docker環境の検出状況
- 各ディレクトリの存在と権限
- ファイル生成の詳細過程
- 最終的なファイル保存場所

### 2. 手動でのファイル確認

```bash
# ホスト側での確認
ls -la /Users/kasiwamochi/Document/Lab2501/server_transfer_package/results/

# 実行中のコンテナ内での確認
docker exec -it llama-entity-matching ls -la /app/results_wdc/run_1k_wdc/evaluation_results/
```

### 3. コンテナ内での直接実行

```bash
# コンテナに接続
docker exec -it llama-entity-matching bash

# 手動でスクリプト実行
python3 test_llama_docker_fixed.py \
  --pairs_csv "results_wdc/run_1k_wdc/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv" \
  --ground_truth_yaml "benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml" \
  --limit_pairs 1
```

## ⚠️ トラブルシューティング

### 問題1: 権限エラー

```bash
# ホスト側でディレクトリの権限を修正
chmod 777 /Users/kasiwamochi/Document/Lab2501/server_transfer_package/results/
chmod 777 /Users/kasiwamochi/Document/Lab2501/server_transfer_package/cache/
```

### 問題2: ボリュームマウントが機能しない

```bash
# 絶対パスを使用してマウント
docker run -it --rm \
  -v "/Users/kasiwamochi/Document/Lab2501/server_transfer_package/results:/app/results_wdc/run_1k_wdc/evaluation_results" \
  llama-evaluation-fixed
```

### 問題3: ファイルが見つからない

スクリプトは複数の場所を試行するため、以下をすべて確認：
- `./results/`
- `./cache/`
- コンテナログでの出力先表示

## 📊 期待される出力

正常に実行された場合、以下のファイルが生成されます：

1. **詳細CSVファイル**: `docker_llama_eval_llama3.1_YYYYMMDD_HHMMSS_details.csv`
   - 各ペアの評価結果
   - 正解ラベルと予測ラベル
   - 信頼度スコア

2. **レポートファイル**: `docker_llama_eval_llama3.1_YYYYMMDD_HHMMSS_report.txt`
   - 評価サマリー
   - 混合行列
   - 実行環境情報

3. **キャッシュファイル**: `llama_evaluation_cache.pkl`
   - LLM評価結果のキャッシュ
   - 再実行時の高速化用

## 🎯 次のステップ

1. 修正版を使用してローカルでテスト
2. 結果ファイルの生成を確認
3. サーバー環境での実行
4. 本格的な評価実行（ペア数を増やす）
