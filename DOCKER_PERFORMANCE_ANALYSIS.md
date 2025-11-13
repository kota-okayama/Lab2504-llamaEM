# Docker実行時の性能分析

## 🔍 性能への影響要因

### 1. **CPU性能**
- **影響度**: 軽微 (5-10%程度の低下)
- **理由**: Dockerのオーバーヘッドは最小限
- **LLM推論**: ネイティブとほぼ同等

### 2. **メモリアクセス**
- **影響度**: 軽微 (2-5%程度の低下)
- **理由**: Dockerはホストメモリを直接使用
- **Ollamaモデル**: メモリ使用量は変わらず

### 3. **ディスクI/O**
- **影響度**: 中程度 (10-20%程度の低下)
- **理由**: ボリュームマウントのオーバーヘッド
- **影響箇所**: ファイル読み込み、結果保存

### 4. **ネットワーク**
- **影響度**: なし
- **理由**: localhost通信（コンテナ内）
- **Ollama API**: 内部通信のため影響なし

## 📈 推定性能比較

| 実行環境 | 平均処理時間/ペア | 全ペア評価時間 | 性能低下 |
|---------|------------------|----------------|----------|
| ローカル | 1.62秒 | 2.8時間 | - |
| Docker | 1.8-2.0秒 | 3.1-3.4時間 | 10-25% |

## 🎯 Docker使用の判断基準

### ✅ **Docker使用を推奨する場合**
- 共用サーバーでの実行（環境汚染防止）
- 再現性が重要な実験
- 複数環境での一貫した実行
- 長時間実行でも問題ない場合

### ⚠️ **ローカル実行を推奨する場合**
- 最高性能が必要
- 開発・デバッグ段階
- 短時間での結果確認が必要
- リソースが限られている場合

## 🚀 性能最適化のための推奨事項

### Docker実行時の最適化
1. **リソース制限の調整**
   ```yaml
   deploy:
     resources:
       limits:
         memory: 16G    # メモリを増やす
         cpus: '8.0'    # CPU数を増やす
   ```

2. **ボリュームマウントの最適化**
   ```yaml
   volumes:
     - type: bind
       source: ./results
       target: /app/results
       bind:
         propagation: cached  # macOS用最適化
   ```

3. **並列処理の活用**
   - MAX_CONCURRENT_REQUESTSを増やす
   - ただし、Ollamaの制限に注意

## 📊 実測値での検証方法

### 小規模テスト（10ペア）
```bash
# ローカル実行
time python3 test_llama_evaluation_clean.py --limit_pairs 10

# Docker実行  
time docker-compose up
```

### 性能測定スクリプト
```python
import time
import statistics

def measure_performance(pairs_count=10):
    times = []
    for i in range(3):  # 3回実行
        start = time.time()
        # 評価実行
        end = time.time()
        times.append(end - start)
    
    avg_time = statistics.mean(times)
    return avg_time / pairs_count  # 秒/ペア
```

## 🎯 推奨アプローチ

1. **開発段階**: ローカル実行で高速テスト
2. **本格実行**: Dockerで再現性確保
3. **性能重視**: ローカル + 結果をDocker環境で検証
