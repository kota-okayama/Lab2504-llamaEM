# 🐳 Docker環境での1ペアテストガイド

## 📋 テスト目的
サーバーでの本格実験前に、Docker環境で1ペアだけテストして以下を確認：
- Dockerイメージが正しくビルドされるか
- Ollamaが正常に動作するか
- 結果ファイルが正しく生成されるか
- キャッシュ機能が動作するか

## 🚀 テスト実行方法

### 方法1: 自動テストスクリプト（推奨）
```bash
cd /path/to/server_transfer_package
./test_docker_1pair.sh
```

### 方法2: 手動実行
```bash
# Step 1: イメージビルド
docker build -t llama-evaluation-test .

# Step 2: 結果ディレクトリ作成
mkdir -p results cache

# Step 3: 1ペアテスト実行
docker run --rm \
  -v $(pwd)/results:/app/results_wdc/run_1k_wdc/evaluation_results \
  -v $(pwd)/cache:/app/cache \
  -e LIMIT_PAIRS=1 \
  -e MAX_CONCURRENT=1 \
  --memory=4g \
  --cpus=2 \
  llama-evaluation-test

# Step 4: 結果確認
ls -la results/
cat results/llama_eval_*_report.txt
```

## 📊 期待される結果

### 正常実行時の出力例
```
=== Docker内でのLlama実験開始 ===
開始時刻: 2025-10-12 15:10:00
設定:
  モデル: llama3.1
  制限ペア数: 1
  最大同時実行数: 1

Ollamaサーバーを起動中...
✓ Ollamaサーバーが起動しました
モデル 'llama3.1' をダウンロード中...
✓ モデルのダウンロードが完了しました
✓ 必要なファイルが確認できました

実験を開始します...
モデル 'llama3.1' で 1 ペアのOllama評価を開始します...
評価中 (llama3.1): 100%|████████████| 1/1 [00:05<00:00, 5.23s/ペア]
モデル 'llama3.1' でのOllama評価完了。エラー: 0件。

✓ 実験が正常に完了しました
終了時刻: 2025-10-12 15:12:30
```

### 生成される結果ファイル
```
results/
├── llama_eval_llama3.1_YYYYMMDD_HHMMSS_details.csv    # 詳細結果
└── llama_eval_llama3.1_YYYYMMDD_HHMMSS_report.txt     # サマリーレポート

cache/
└── llama_evaluation_cache.pkl                          # キャッシュファイル
```

## 🔍 結果の検証ポイント

### 1. 実行時間
- **初回実行**: 2-5分（Llamaモデルダウンロード含む）
- **2回目以降**: 10-30秒（キャッシュ効果）

### 2. 結果ファイル内容
```bash
# 詳細結果CSV（例）
record_id_1,record_id_2,ground_truth_similar,predicted_similar,score,error
abc123,def456,False,False,0.2,

# レポートファイル（抜粋）
## ペアワイズ評価結果
- 適合率: 0.0000
- 再現率: 0.0000  
- F1スコア: 0.0000
- エラー数: 0
```

### 3. 混合行列
```
  +----------------+-----------------+-----------------+
  |  Ground Truth  | Predicted: Pos  | Predicted: Neg  |
  +================+=================+=================+
  | Positive       | TP: 0            | FN: 0            |
  +----------------+-----------------+-----------------+
  | Negative       | FP: 0            | TN: 1            |
  +----------------+-----------------+-----------------+
```

## 🔧 トラブルシューティング

### Docker関連エラー
```bash
# Dockerが見つからない場合
sudo apt install docker.io
sudo systemctl start docker
sudo usermod -aG docker $USER  # 再ログイン必要

# 権限エラーの場合
sudo docker run ...
```

### メモリ不足エラー
```bash
# メモリ制限を減らす
docker run --memory=2g ...

# 同時実行数を1に
-e MAX_CONCURRENT=1
```

### Ollamaダウンロードエラー
```bash
# ネットワーク確認
curl -I https://ollama.com

# 手動でモデル確認
docker exec -it <container> ollama list
```

## 📈 次のステップ

### 1ペアテスト成功後
```bash
# 10ペアテスト
./run_docker_experiment.sh 10 2

# 100ペアテスト  
./run_docker_experiment.sh 100 3

# 本格実験
./run_docker_experiment.sh 1000 2
```

## 🧹 テスト後のクリーンアップ

```bash
# テスト用イメージ削除
docker rmi llama-evaluation-test

# システムクリーンアップ
docker system prune -f
```

---

**1ペアテストが成功すれば、大規模実験も安心して実行できます！**
