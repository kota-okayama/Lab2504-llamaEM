#!/bin/bash
# モデルダウンロード問題の解決スクリプト

set -e

echo "=========================================="
echo "  Ollamaモデル事前ダウンロードスクリプト"
echo "=========================================="
echo ""

cd /home/okayama/server_transfer_package

# 1. 現在のコンテナを停止
echo "1️⃣  現在のコンテナを停止中..."
docker-compose -f docker-compose-optimized.yml down
echo "✅ 停止完了"
echo ""

# 2. 一時的なOllamaコンテナを起動してモデルをダウンロード
echo "2️⃣  一時的なOllamaコンテナを起動してモデルをダウンロード..."
echo ""

# 既存のボリュームを使用
docker run -d \
  --gpus all \
  --name ollama_temp \
  -v server_transfer_package_ollama_models:/root/.ollama \
  -p 11434:11434 \
  ollama/ollama

echo "⏳ Ollamaサーバーの起動を待機中..."
sleep 5

# サーバーが起動するまで待機
for i in {1..30}; do
    if curl -s http://localhost:11434/api/tags >/dev/null 2>&1; then
        echo "✅ Ollamaサーバーが起動しました"
        break
    fi
    if [ $i -eq 30 ]; then
        echo "❌ Ollamaサーバーの起動に失敗しました"
        docker stop ollama_temp
        docker rm ollama_temp
        exit 1
    fi
    echo "  待機中... ($i/30)"
    sleep 2
done
echo ""

# 3. モデルをダウンロード
echo "3️⃣  llama3.1:70b モデルをダウンロード中..."
echo "   （これには5-10分かかる場合があります）"
echo ""

docker exec ollama_temp ollama pull llama3.1:70b

echo ""
echo "✅ モデルのダウンロード完了"
echo ""

# 4. ダウンロードしたモデルを確認
echo "4️⃣  ダウンロードしたモデルを確認..."
docker exec ollama_temp ollama list
echo ""

# 5. 一時コンテナを停止・削除
echo "5️⃣  一時コンテナをクリーンアップ中..."
docker stop ollama_temp
docker rm ollama_temp
echo "✅ クリーンアップ完了"
echo ""

echo "=========================================="
echo "  🎉 モデルのダウンロードが完了しました！"
echo "=========================================="
echo ""
echo "次のステップ:"
echo "  1. 全データセット実行:"
echo "     ./run_all_datasets_commands.sh"
echo ""
echo "  2. または、個別に実行:"
echo "     MODEL_NAME=llama3.1:70b \\"
echo "     PAIRS_CSV=... \\"
echo "     GROUND_TRUTH_YAML=... \\"
echo "     OUTPUT_DIR=... \\"
echo "     docker-compose -f docker-compose-optimized.yml up --build"
echo ""
echo "モデルは永続ボリュームに保存されているため、"
echo "次回以降はダウンロード不要です。"
echo ""





































