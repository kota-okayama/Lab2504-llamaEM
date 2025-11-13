# サーバー転送パッケージ - セットアップ手順

## 📦 パッケージ内容

このパッケージには、レンタルサーバーでLlamaエンティティマッチング実験を実行するために必要なすべてのファイルが含まれています。

```
server_transfer_package/
├── test_llama_evaluation_clean.py                    # メイン評価スクリプト
├── server_run_script.sh                              # サーバー実行用スクリプト
├── server_setup_guide.md                             # 詳細セットアップガイド
├── requirements.txt                                   # Python依存関係
├── README_SERVER_SETUP.md                            # このファイル
├── benchmark/product_wdc/wdc_valid/small_clusters/1k/
│   └── test_subset_1.yml                            # テストデータ（1000レコード）
└── results_wdc/run_1k_wdc/llm_evaluation_pairs/
    └── candidate_pairs_from_test_subset_1_k10.csv   # 候補ペア（6147ペア）
```

## 🚀 クイックスタート（Linux サーバー用）

### 1. ファイル転送
このパッケージ全体をサーバーにアップロード（リモートデスクトップ経由でドラッグ&ドロップ）

### 2. サーバー側セットアップ
```bash
# プロジェクトディレクトリに移動
cd /path/to/server_transfer_package

# Ollamaインストール
curl -fsSL https://ollama.com/install.sh | sh

# Python依存関係インストール
pip3 install -r requirements.txt

# Ollamaサーバー起動
ollama serve &

# Llamaモデルダウンロード
ollama pull llama3.1

# 実行権限付与
chmod +x server_run_script.sh
```

### 3. 実行
```bash
# テスト実行（100ペア）
./server_run_script.sh

# または直接実行
python3 test_llama_evaluation_clean.py \
    --pairs_csv "results_wdc/run_1k_wdc/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv" \
    --ground_truth_yaml "benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml" \
    --model "llama3.1" \
    --limit_pairs 100
```

## 📊 ローカルテスト結果（参考）

**実行環境**: macOS + Ollama + Llama3.1
**テスト規模**: 10ペア
**結果**:
- 処理時間: 60.24秒（平均6.024秒/ペア）
- F1スコア: 0.2857
- 適合率: 0.1667
- 再現率: 1.0000
- エラー: 0件

## ⚙️ カスタマイズ設定

`server_run_script.sh` 内で以下を調整可能：

```bash
# 評価ペア数（サーバー性能に応じて調整）
LIMIT_PAIRS=100  # 推奨: 100-1000

# 同時実行数（CPUコア数に応じて調整）
--max_concurrent 3  # 推奨: 1-5

# 使用モデル
MODEL="llama3.1"  # または "llama3.1:8b" (軽量版)
```

## 🔧 トラブルシューティング

### メモリ不足の場合:
```bash
# 軽量モデルを使用
ollama pull llama3.1:8b
# server_run_script.sh内のMODEL="llama3.1:8b"に変更
```

### 処理が遅い場合:
```bash
# 同時実行数を減らす
--max_concurrent 1

# 評価ペア数を減らす
LIMIT_PAIRS=50
```

### ディスク容量不足の場合:
```bash
# 使用量確認
df -h

# Llamaモデルサイズ確認
ollama list
```

## 📈 スケールアップ

### 全ペア実行（6147ペア）:
```bash
# server_run_script.sh内で LIMIT_PAIRS をコメントアウト
# LIMIT_PAIRS=100  # この行をコメントアウト

# 推定実行時間: 6147ペア × 6秒 ≈ 10時間
```

### バックグラウンド実行:
```bash
# 長時間実行用
nohup ./server_run_script.sh > experiment.log 2>&1 &

# 進捗確認
tail -f experiment.log
```

## 📁 結果ファイル

実行後、以下のファイルが生成されます：
```
results_wdc/run_1k_wdc/evaluation_results/
├── llama_eval_llama3.1_[timestamp]_details.csv    # 詳細結果
├── llama_eval_llama3.1_[timestamp]_report.txt     # サマリーレポート
└── llama_evaluation_cache.pkl                     # キャッシュファイル
```

## 🔄 結果のローカル転送

```bash
# サーバーからローカルへ結果をダウンロード
scp -r user@server:/path/to/results_wdc/run_1k_wdc/evaluation_results/ ./server_results/
```

---

**サポート**: 詳細な手順は `server_setup_guide.md` を参照してください。


