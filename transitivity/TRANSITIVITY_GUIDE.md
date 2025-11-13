# 推移律検証機能 ガイド

このガイドでは、推移律（transitivity）検証を用いた偽陽性削減機能の使い方を説明します。

## 📋 概要

### 推移律とは

```
IF アンカー ≈ A AND アンカー ≈ B
THEN A ≈ B であるべき（推移律）
```

この原則に違反する場合、偽陽性（False Positive）の可能性があります。

### 実行フロー（1回のLLM呼び出し内）

```
1. 一次判定（Primary Selection）
   アンカーに対して一致する候補を選択 + 理由を出力
   
2. 推移律検証（Transitivity Verification）
   選択された候補間のペアワイズ検証 + 理由を出力
   
3. 最終判断（Final Decision）
   推移律違反を検出し、保守的に除外 + 理由を出力
```

## 🚀 クイックスタート

### 1. 基本的な実行

```bash
# WDCデータセットで実行
./run_transitivity_test.sh wdc

# 他のデータセット
./run_transitivity_test.sh bib
./run_transitivity_test.sh music
./run_transitivity_test.sh person
./run_transitivity_test.sh walmart
```

### 2. カスタム実行

```bash
# モデルを指定
MODEL=llama3.1:70b ./run_transitivity_test.sh wdc

# 同時実行数を変更
MAX_CONCURRENT=10 ./run_transitivity_test.sh wdc

# 直接Pythonスクリプトを実行
python3 evaluate_selecting_with_transitivity.py \
  --candidates_json results_wdc/run_1k_ite0_wdc/graphs/knn_graph_full_k10.json \
  --ground_truth_yaml benchmark/product_wdc/wdc_valid/small_clusters/1k/test_subset_1.yml \
  --data_type wdc_product \
  --model llama3.1:8b \
  --max_concurrent 5
```

## 📊 出力形式

### JSONL形式の結果ファイル

各行が1アンカーの評価結果を含みます：

```json
{
  "anchor_id": "record_123",
  "candidate_ids": ["A", "B", "C", "D", "E"],
  
  "primary_selection": {
    "selected": [1, 2, 3],
    "reasoning": {
      "1": "Same author and title with minor spelling variations",
      "2": "Identical ISBN and publication year",
      "3": "Same title, author name slightly different"
    }
  },
  
  "transitivity_verification": {
    "pairs": [
      {
        "pair": [1, 2],
        "match": true,
        "reasoning": "Both have same author and similar titles"
      },
      {
        "pair": [1, 3],
        "match": true,
        "reasoning": "Same title and author with spelling variations"
      },
      {
        "pair": [2, 3],
        "match": false,
        "reasoning": "ISBNs differ significantly, likely different editions"
      }
    ],
    "violations": [
      {
        "records": [2, 3],
        "description": "Records 2 and 3 both match anchor but not each other"
      }
    ]
  },
  
  "final_decision": {
    "selected": [1],
    "excluded": [2, 3],
    "reasoning": "Conservative approach: excluded records 2 and 3 due to transitivity violation"
  },
  
  "llm_raw_response": "...",
  "attempt": 1
}
```

### ファイル保存場所

```
results_<dataset>/run_1k_ite0_<dataset>/evaluation_results/
└── transitivity_eval_<model>_<timestamp>.jsonl
```

## 📈 結果の分析

### 自動分析

```bash
# 結果ファイルを分析
python3 analyze_transitivity_results.py \
  results_wdc/run_1k_ite0_wdc/evaluation_results/transitivity_eval_llama3.1_8b_20251026_123456.jsonl

# 違反ケースを別ファイルに保存
python3 analyze_transitivity_results.py \
  results_wdc/run_1k_ite0_wdc/evaluation_results/transitivity_eval_llama3.1_8b_20251026_123456.jsonl \
  --save_violations
```

### 分析レポートの内容

1. **一次選択の統計**
   - 平均選択数、最大/最小選択数
   - 選択数の分布

2. **最終選択の統計**
   - 推移律検証後の選択数
   - 除外による変化

3. **推移律違反の統計**
   - 違反検出率
   - 除外されたレコード数
   - 違反ケースの詳細

4. **パース試行回数**
   - 1回目で成功したケース
   - リトライが必要だったケース

5. **理由の分析**
   - よく使われるキーワード
   - 判断の根拠パターン

## 🔧 実装の詳細

### プロンプト設計

システムプロンプト：
```
You are an expert at entity matching with logical reasoning capabilities.

Your task involves THREE stages in a single response:

STAGE 1 - PRIMARY SELECTION:
Identify which candidates match the anchor record. 
Provide reasoning for EACH selection.

STAGE 2 - TRANSITIVITY VERIFICATION:
For each pair of selected records, verify if they match each other.
Check ALL pairs and provide reasoning for EACH comparison.
Identify any transitivity violations.

STAGE 3 - FINAL DECISION:
Based on transitivity violations, provide your final selection.
Use CONSERVATIVE approach: exclude ALL records involved in ANY violation.
Explain which records were excluded and why.

Output in JSON format ONLY.
```

### 保守的アプローチの詳細

推移律違反が検出された場合：

```
例: A-B一致, A-C一致, B-C不一致
→ B, C両方を除外
→ 最終結果: [A]
```

複数違反の場合：
```
例: A-B一致, A-C一致, A-D一致, B-C不一致, B-D不一致, C-D一致
→ 違反に関与するB, C, D全てを除外
→ 最終結果: [A]
```

### パース失敗時のリトライ

- 最大3回までリトライ
- 各リトライ間に1秒の待機
- 3回失敗した場合はエラーとして記録

### 検証順序

- ペアの検証順序はランダム（バイアス回避）
- LLMに任せる実装（プロンプトで順序指定なし）

## 📊 期待される効果

### メリット

1. **偽陽性の削減**: 一貫性のないマッチングを除外
2. **精度向上**: Precisionの向上
3. **信頼性向上**: 論理的に一貫したクラスタリング

### トレードオフ

1. **再現率の低下**: 保守的アプローチにより真陽性も除外される可能性
2. **計算コスト増加**: 選択数nに対してO(n²)の検証
3. **実行時間増加**: より長いプロンプトとレスポンス

## 🔍 分析可能な項目

### 1. 推移律違反の傾向

```python
# 違反が多いデータタイプ
# 違反が多いアンカーの特徴
# 違反パターンの分類
```

### 2. LLMの判断理由

```python
# よく使われる理由のカテゴリ
# 一次判定と推移律検証での理由の違い
# 除外判断の根拠
```

### 3. パフォーマンス分析

```python
# 推移律検証前後のPrecision/Recall
# 違反検出率とF1スコアの関係
# モデル間の比較
```

## 🆚 通常のSelecting戦略との比較

| 項目 | 通常版 | 推移律検証版 |
|------|--------|-------------|
| LLM呼び出し | 1回（選択のみ） | 1回（3段階） |
| 出力形式 | `[1][3][5]` | JSON形式 |
| 理由の出力 | なし | 各段階で詳細な理由 |
| 偽陽性対策 | なし | 推移律検証 |
| 実行時間 | 短い | やや長い |
| トークン数 | 少ない | 多い |
| キャッシュファイル | `llm_evaluation_cache.pkl` | `llm_evaluation_cache_transitivity.pkl` |

## 💡 使用例

### 例1: 単一データセットのテスト

```bash
# WDCデータセットで推移律検証を実行
./run_transitivity_test.sh wdc

# 結果を分析
python3 analyze_transitivity_results.py \
  results_wdc/run_1k_ite0_wdc/evaluation_results/transitivity_eval_*.jsonl
```

### 例2: モデル比較

```bash
# 8bモデルで実行
MODEL=llama3.1:8b ./run_transitivity_test.sh wdc

# 70bモデルで実行
MODEL=llama3.1:70b ./run_transitivity_test.sh wdc

# 結果を比較分析
```

### 例3: 違反ケースの詳細分析

```bash
# 違反ケースを保存
python3 analyze_transitivity_results.py \
  results_wdc/run_1k_ite0_wdc/evaluation_results/transitivity_eval_*.jsonl \
  --save_violations

# 保存されたJSONファイルを確認
cat results_wdc/run_1k_ite0_wdc/evaluation_results/transitivity_eval_*_violations.json | jq .
```

## ⚠️ 注意事項

1. **トークン数**: 候補数が多い場合、トークン制限に達する可能性があります
2. **実行時間**: 通常のSelecting戦略より時間がかかります
3. **キャッシュ**: 別のキャッシュファイルを使用するため、通常版とは独立
4. **JSON解析**: LLMがJSON形式で出力しない場合、リトライが発生します

## 🐛 トラブルシューティング

### エラー: "JSON解析エラー"

LLMがJSON形式で出力していません。
- リトライ機能により自動的に再試行されます
- 3回失敗した場合はエラーとして記録されます

### エラー: "トークン制限"

候補数が多すぎる可能性があります。
- 候補数を減らす（KNNのkを小さくする）
- より大きなコンテキストウィンドウを持つモデルを使用

### 違反検出率が低い

以下の可能性があります：
- データセットの品質が高い（違反が少ない）
- LLMの判定が一貫している
- 候補の選択数が少ない（ペア数が少ない）

## 📚 関連ファイル

- `evaluate_selecting_with_transitivity.py` - メインスクリプト
- `analyze_transitivity_results.py` - 分析スクリプト
- `run_transitivity_test.sh` - 実行スクリプト
- `evaluate_finetuning_performance_async_selecting.py` - 通常版
- `SELECTING_STRATEGY_GUIDE.md` - 通常版のガイド

---

**質問やフィードバックがあれば、結果ファイルと共にお知らせください。**
































