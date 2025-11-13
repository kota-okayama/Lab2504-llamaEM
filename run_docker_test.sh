#!/bin/bash
# Docker修正版テストスクリプト

echo "🐳 Docker修正版テスト開始"
echo "作業ディレクトリ: $(pwd)"

# 結果ディレクトリの準備
mkdir -p results cache
chmod 777 results cache

echo "📁 ディレクトリ準備完了:"
echo "  results/: $(ls -ld results/)"
echo "  cache/: $(ls -ld cache/)"

# Docker Composeでビルドと実行
echo "🔨 Dockerイメージのビルド..."
docker-compose build

echo "🚀 Dockerコンテナの実行..."
docker-compose up

echo "📋 実行後の結果確認:"
echo "ホスト側結果ディレクトリ:"
ls -la results/ 2>/dev/null || echo "  (ファイルなし)"

echo "ホスト側キャッシュディレクトリ:"
ls -la cache/ 2>/dev/null || echo "  (ファイルなし)"

echo "✅ Docker修正版テスト完了"
