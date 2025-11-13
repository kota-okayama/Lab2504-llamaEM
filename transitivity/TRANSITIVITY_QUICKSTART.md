# 推移律検証 クイックスタート

## 🎯 これは何？

Selecting戦略に**推移律検証**を追加し、偽陽性を削減する機能です。

### 簡単に言うと

```
通常: アンカーに対して [A, B, C] が一致
      → そのまま採用

推移律検証: アンカーに対して [A, B, C] が一致
           → A-B, A-C, B-C も一致するか確認
           → B-C が不一致なら B, C を除外
           → 最終結果: [A]
```

## 🚀 5分で実行

### 1. 前提条件確認

```bash
# Ollamaサーバーが起動しているか確認
curl http://localhost:11434/api/tags

# 起動していない場合
ollama serve &

# モデルをダウンロード（初回のみ）
ollama pull llama3.1:8b
```

### 2. 実行

```bash
# WDCデータセットで実行
./run_transitivity_test.sh wdc

# 他のデータセット
./run_transitivity_test.sh bib      # Bib Kyoto
./run_transitivity_test.sh music    # Music Leipzig
./run_transitivity_test.sh person   # Persons Leipzig
./run_transitivity_test.sh walmart  # Walmart-Amazon
```

### 3. 結果確認

実行後、自動的に分析を実行するか聞かれます。
`y` を入力すると、統計レポートが表示されます。

## 📊 何が出力される？

### 1. 評価結果ファイル（JSONL形式）

```
results_<dataset>/run_1k_ite0_<dataset>/evaluation_results/
└── transitivity_eval_llama3.1_8b_YYYYMMDD_HHMMSS.jsonl
```

各行が1アンカーの詳細な評価結果を含みます：
- 一次判定（理由付き）
- 推移律検証（ペアごとの判定と理由）
- 最終判断（除外の理由）

### 2. 分析レポート

```bash
python3 analyze_transitivity_results.py <結果ファイル>
```

以下の統計が表示されます：
- 一次選択の統計（平均選択数、分布）
- 最終選択の統計（除外後の選択数）
- 推移律違反の統計（違反率、除外数）
- 違反ケースの詳細
- LLMの判断理由分析

## 🔧 カスタマイズ

### モデルを変更

```bash
MODEL=llama3.1:70b ./run_transitivity_test.sh wdc
```

### 同時実行数を変更

```bash
MAX_CONCURRENT=10 ./run_transitivity_test.sh wdc
```

### 直接実行

```bash
python3 evaluate_selecting_with_transitivity.py \
  --candidates_json results_wdc/run_1k_ite0_wdc/graphs/knn_graph_full_k10.json \
  --ground_truth_yaml benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml \
  --data_type wdc_product \
  --model llama3.1:8b
```

## 📈 結果の見方

### 分析レポート例

```
==========================================
推移律検証評価 - 分析レポート
==========================================

総アンカー数: 1000

--- 一次選択の統計 ---
  平均選択数: 2.3
  最大選択数: 5
  最小選択数: 0
  選択数分布:
    0個選択: 100アンカー
    1個選択: 400アンカー
    2個選択: 300アンカー
    3個選択: 150アンカー
    4個選択: 40アンカー
    5個選択: 10アンカー

--- 最終選択の統計 ---
  平均選択数: 1.8
  最大選択数: 4
  最小選択数: 0

--- 推移律違反の統計 ---
  違反検出数: 120アンカー (12.0%)
  除外されたレコード総数: 280
  違反あたり平均除外数: 2.3

--- 違反ケースの詳細 ---
  [1] アンカー: record_123
      一次選択: 3個 → 最終選択: 1個
      違反数: 1
        - レコード [2, 3]: ISBNs differ significantly...
```

### 重要な指標

1. **違反検出率**: 推移律違反が見つかったアンカーの割合
   - 高い（>20%）: データの品質問題 or LLMの判定が不安定
   - 低い（<5%）: データの品質が高い or LLMが一貫している

2. **平均除外数**: 違反あたり除外されたレコード数
   - 高い: 保守的アプローチが強く働いている
   - 低い: 違反が局所的

3. **一次→最終の変化**: 選択数の減少
   - 大きい: 推移律検証の効果が大きい
   - 小さい: 一次判定が既に高品質

## 🆚 通常版との違い

| 項目 | 通常版 | 推移律検証版 |
|------|--------|-------------|
| スクリプト | `evaluate_finetuning_performance_async_selecting.py` | `evaluate_selecting_with_transitivity.py` |
| 実行 | `run_single_dataset_selecting.sh` | `run_transitivity_test.sh` |
| 出力 | 選択番号のみ | 詳細な理由付きJSON |
| 偽陽性対策 | なし | 推移律検証 |
| 実行時間 | 短い | やや長い |

## 💡 使い分け

### 通常版を使う場合
- 高速に評価したい
- 大量のデータセットを処理
- 一次判定の精度が十分高い

### 推移律検証版を使う場合
- 偽陽性を減らしたい
- LLMの判断過程を分析したい
- データの品質を詳細に調査

## 🐛 よくある問題

### Q: "JSON解析エラー"が出る
A: LLMがJSON形式で出力していません。自動的にリトライされます（最大3回）。

### Q: 実行が遅い
A: 推移律検証は通常版より時間がかかります。`MAX_CONCURRENT`を増やすと高速化できます。

### Q: 違反が全く検出されない
A: データセットの品質が高いか、LLMの判定が一貫しています。正常です。

### Q: 違反が多すぎる（>30%）
A: データの品質問題か、LLMの判定が不安定です。モデルを変更してみてください。

## 📚 詳細情報

詳しい情報は以下を参照：
- **詳細ガイド**: `TRANSITIVITY_GUIDE.md`
- **通常版ガイド**: `SELECTING_STRATEGY_GUIDE.md`

## 🎉 次のステップ

1. **単一データセットでテスト**
   ```bash
   ./run_transitivity_test.sh wdc
   ```

2. **結果を分析**
   ```bash
   python3 analyze_transitivity_results.py <結果ファイル> --save_violations
   ```

3. **違反ケースを確認**
   ```bash
   cat <結果ファイル>_violations.json | jq .
   ```

4. **モデルを比較**
   ```bash
   MODEL=llama3.1:8b ./run_transitivity_test.sh wdc
   MODEL=llama3.1:70b ./run_transitivity_test.sh wdc
   ```

---

**準備完了！実行してみましょう！** 🚀
































