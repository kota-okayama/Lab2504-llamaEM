# 🎯 最終実行推奨案

## 📊 性能比較結果

| 実行環境 | 成功率 | 処理時間/ペア | 全ペア推定時間 | 推奨度 |
|----------|--------|---------------|----------------|--------|
| **ローカル実行** | 100% | 1-8秒 | **2-8時間** | ⭐⭐⭐⭐⭐ |
| **サーバー直接実行** | 95%+ | 5-15秒 | **8-25時間** | ⭐⭐⭐⭐ |
| **Docker実行** | 20% | 112秒 | **192時間** | ⭐ |

## 🚀 推奨実行方法

### **方法1: ローカル実行（最推奨）**

```bash
cd /Users/kasiwamochi/Document/Lab2501

# 全ペア評価実行
python3 server_transfer_package/test_llama_evaluation_clean.py \
  --pairs_csv "server_transfer_package/results_wdc/run_1k_wdc/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv" \
  --ground_truth_yaml "server_transfer_package/benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml" \
  --model "llama3.1" \
  --ollama_url "http://localhost:11434"
```

**メリット:**
- ✅ 最高性能（1-8秒/ペア）
- ✅ 100%成功率
- ✅ 2-8時間で完了
- ✅ リアルタイム監視可能

### **方法2: サーバー直接実行**

```bash
# サーバー上で（Docker外）
python3 test_llama_evaluation_clean.py \
  --pairs_csv "results_wdc/run_1k_wdc/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv" \
  --ground_truth_yaml "benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml" \
  --model "llama3.1"
```

**メリット:**
- ✅ 高性能（5-15秒/ペア）
- ✅ 環境分離（仮想環境使用）
- ✅ 8-25時間で完了

### **方法3: 段階的実行**

```bash
# 段階1: 100ペアでテスト
python3 test_llama_evaluation_clean.py --limit_pairs 100

# 段階2: 1000ペアで中規模テスト  
python3 test_llama_evaluation_clean.py --limit_pairs 1000

# 段階3: 全ペア実行
python3 test_llama_evaluation_clean.py
```

## 🔧 実行前の準備

### **ローカル環境での準備**

1. **Ollamaサーバー確認**
```bash
curl -s http://localhost:11434/api/tags
```

2. **モデル確認**
```bash
ollama list | grep llama3.1
```

3. **ディスク容量確認**
```bash
df -h
# 結果ファイル用に最低5GB確保
```

### **実行時の監視**

1. **進捗監視**
```bash
# 別ターミナルで結果ファイルを監視
watch -n 30 "ls -la results_wdc/run_1k_wdc/evaluation_results/llama_eval_*"
```

2. **システムリソース監視**
```bash
# CPU/メモリ使用量監視
top -p $(pgrep -f llama)
```

## 📈 実行計画

### **推奨スケジュール**

1. **準備段階（30分）**
   - 環境確認
   - 小規模テスト（10ペア）
   - 監視設定

2. **本格実行（2-8時間）**
   - 全ペア評価実行
   - 定期的な進捗確認
   - エラー監視

3. **結果確認（30分）**
   - 結果ファイル検証
   - 統計分析
   - バックアップ作成

### **エラー対策**

1. **タイムアウト対策**
```bash
# タイムアウト延長版使用
python3 test_llama_evaluation_timeout_fix.py
```

2. **中断・再開機能**
```bash
# キャッシュにより自動的に中断箇所から再開
# 手動中断: Ctrl+C
# 再実行: 同じコマンドで自動継続
```

## 🎯 最終推奨

**ローカル実行を強く推奨します：**

1. **最高の性能と信頼性**
2. **完全な制御とモニタリング**
3. **合理的な実行時間（2-8時間）**
4. **トラブルシューティングが容易**

**実行コマンド:**
```bash
cd /Users/kasiwamochi/Document/Lab2501
python3 server_transfer_package/test_llama_evaluation_clean.py \
  --pairs_csv "server_transfer_package/results_wdc/run_1k_wdc/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv" \
  --ground_truth_yaml "server_transfer_package/benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml"
```

この方法で6,145ペアの全評価を効率的に完了できます！
