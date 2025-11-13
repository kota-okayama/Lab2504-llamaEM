# 📁 出力ディレクトリ指定機能の使用方法

## 🎯 概要

Llama評価スクリプトに出力ディレクトリを柔軟に指定できる機能を追加しました。
ハードコードされたパスを避け、実行環境に応じて適切な出力先を設定できます。

## 🚀 基本的な使用方法

### 1. ローカル実行（カスタム出力ディレクトリ指定）

```bash
python3 test_llama_evaluation_clean.py \
  --pairs_csv "results_wdc/run_1k_wdc/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv" \
  --ground_truth_yaml "benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml" \
  --model "llama3.1" \
  --limit_pairs 5 \
  --output_dir "/path/to/your/custom/results"
```

### 2. ローカル実行（デフォルト出力ディレクトリ）

```bash
python3 test_llama_evaluation_clean.py \
  --pairs_csv "results_wdc/run_1k_wdc/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv" \
  --ground_truth_yaml "benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml" \
  --model "llama3.1" \
  --limit_pairs 5
```

**デフォルト出力先**: `{スクリプトのディレクトリ}/results_wdc/run_1k_wdc/evaluation_results`

### 3. Docker実行（環境変数で指定）

```bash
# docker-compose.ymlで設定
OUTPUT_DIR=/app/results_wdc/run_1k_wdc/evaluation_results docker-compose up --build

# または直接Docker実行
docker run -e OUTPUT_DIR="/app/custom_results" -v ./results:/app/custom_results llama-evaluation
```

## 📂 出力ディレクトリの動作

### ローカル環境

| 指定方法 | 出力先 | 説明 |
|----------|--------|------|
| `--output_dir` 指定あり | 指定されたパス | カスタムディレクトリを使用 |
| `--output_dir` 指定なし | `./results_wdc/run_1k_wdc/evaluation_results` | スクリプト相対パス |

### Docker環境

| 指定方法 | 出力先 | 説明 |
|----------|--------|------|
| `--output_dir` 指定あり | 指定されたパス | カスタムディレクトリを使用 |
| `OUTPUT_DIR` 環境変数 | 環境変数の値 | Docker Composeで設定 |
| 指定なし | 自動検出 | `/app/results_wdc/...` → `/app/host_output/...` → `/tmp/...` |

## 🧪 テスト方法

### 機能テストの実行

```bash
cd /path/to/server_transfer_package
python3 test_output_dir_feature.py
```

このテストスクリプトは以下を確認します：
- カスタム出力ディレクトリへの正常な保存
- デフォルト動作の確認
- ファイル生成の検証

### 手動テスト例

```bash
# 1. カスタムディレクトリにテスト実行
mkdir -p /tmp/my_llama_results
python3 test_llama_evaluation_clean.py \
  --pairs_csv "results_wdc/run_1k_wdc/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv" \
  --ground_truth_yaml "benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml" \
  --limit_pairs 1 \
  --output_dir "/tmp/my_llama_results"

# 2. 結果確認
ls -la /tmp/my_llama_results/
```

## 🐳 Docker環境での設定

### docker-compose.yml設定例

```yaml
version: '3.8'
services:
  llama-evaluation:
    build: .
    environment:
      - OUTPUT_DIR=/app/results_wdc/run_1k_wdc/evaluation_results
      - LIMIT_PAIRS=10
    volumes:
      - ./results:/app/results_wdc/run_1k_wdc/evaluation_results
      - ./cache:/app/cache
```

### 実行時の環境変数設定

```bash
# 出力ディレクトリを変更
OUTPUT_DIR=/app/custom_results docker-compose up --build

# 複数の環境変数を設定
OUTPUT_DIR=/app/results LIMIT_PAIRS=20 docker-compose up --build
```

## 📋 生成されるファイル

出力ディレクトリには以下のファイルが生成されます：

```
{output_dir}/
├── llama_eval_{model}_{timestamp}_details.csv    # 詳細結果
├── llama_eval_{model}_{timestamp}_report.txt     # レポート
└── llama_evaluation_cache.pkl                    # キャッシュファイル
```

### ファイル例

```
results_wdc/run_1k_wdc/evaluation_results/
├── llama_eval_llama3.1_20251012_160000_details.csv
├── llama_eval_llama3.1_20251012_160000_report.txt
└── llama_evaluation_cache.pkl
```

## ⚠️ 注意事項

### 権限とアクセス

1. **書き込み権限**: 指定したディレクトリに書き込み権限があることを確認
2. **ディレクトリ作成**: 存在しないディレクトリは自動作成されます
3. **相対パス**: 相対パスはスクリプト実行時の作業ディレクトリからの相対パス

### Docker環境

1. **ボリュームマウント**: 結果をホストに保存するには適切なボリュームマウントが必要
2. **パス指定**: Docker内のパス（`/app/...`）を指定してください
3. **環境変数**: `OUTPUT_DIR`環境変数が最優先されます

## 🔧 トラブルシューティング

### よくある問題

#### 1. 権限エラー

```bash
# エラー例
PermissionError: [Errno 13] Permission denied: '/restricted/path'

# 解決方法
chmod 755 /path/to/output/directory
# または別のディレクトリを指定
```

#### 2. Docker内でファイルが見つからない

```bash
# 問題: ホスト側にファイルが見つからない
# 解決方法: ボリュームマウントを確認
docker-compose.yml:
volumes:
  - ./results:/app/results_wdc/run_1k_wdc/evaluation_results
```

#### 3. 相対パスの問題

```bash
# 問題: 相対パスが期待した場所を指さない
# 解決方法: 絶対パスを使用
--output_dir "/absolute/path/to/results"
```

## 📖 関連ファイル

- `test_llama_evaluation_clean.py`: メインスクリプト（ローカル用）
- `test_llama_docker_fixed.py`: Docker対応版スクリプト
- `docker-compose.yml`: Docker Compose設定
- `docker_run_real_llama.sh`: Docker実行スクリプト
- `test_output_dir_feature.py`: 機能テストスクリプト

## 🎉 使用例

### プロジェクトのresults_wdcディレクトリに保存

```bash
cd /Users/kasiwamochi/Document/Lab2501/server_transfer_package

# 現在のディレクトリのresults_wdcに保存
python3 test_llama_evaluation_clean.py \
  --pairs_csv "results_wdc/run_1k_wdc/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv" \
  --ground_truth_yaml "benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml" \
  --limit_pairs 5 \
  --output_dir "./results_wdc/run_1k_wdc/evaluation_results"
```

この設定により、結果は `/Users/kasiwamochi/Document/Lab2501/server_transfer_package/results_wdc/run_1k_wdc/evaluation_results/` に保存されます。
