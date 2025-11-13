# Llama Entity Matching Evaluation - Docker Image
FROM python:3.9-slim

# 作業ディレクトリを設定
WORKDIR /app

# システムパッケージの更新とcurlのインストール
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Ollamaのインストール
RUN curl -fsSL https://ollama.com/install.sh | sh

# Pythonの依存関係をコピーしてインストール
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# アプリケーションファイルをコピー
COPY test_llama_evaluation_clean.py .
COPY benchmark/ ./benchmark/
COPY results_wdc/ ./results_wdc/

# Ollamaサーバー用のポートを公開
EXPOSE 11434

# 実行用スクリプトを作成
COPY docker_run_script.sh .
COPY docker_run_fixed.sh .
RUN chmod +x docker_run_script.sh docker_run_fixed.sh

# 実行用スクリプトを追加
COPY docker_run_real_llama.sh .
RUN chmod +x docker_run_real_llama.sh

# デフォルトコマンド
CMD ["./docker_run_real_llama.sh"]