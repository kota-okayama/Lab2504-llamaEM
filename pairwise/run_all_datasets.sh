#!/bin/bash
# 全データセット実行スクリプト（llama3.1:8b）

set -e

echo "=========================================="
echo "  全データセット実行スクリプト"
echo "  モデル: llama3.1:8b（テスト用）"
echo "=========================================="
echo ""

# === 共通設定 ===
export MODEL_NAME=llama3.1:8b
export MAX_CONCURRENT=8
export OLLAMA_NUM_PARALLEL=6

# === データセット定義 ===
declare -A DATASETS

# データセット名をキーとして、CSV,YML,OUTPUT_DIRを値とする
DATASETS[bib_kyoto]="results_bibkyoto/run_1k_ite0_kyoto/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv,benchmark/bib_kyoto_20241024/1k/record.yml,results_bibkyoto/run_1k_ite0_kyoto/evaluation_results"
DATASETS[music_leipzig]="results_music/run_1k_ite0_music/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv,benchmark/music_lepizig_20241024/1k/record.yml,results_music/run_1k_ite0_music/evaluation_results"
DATASETS[persons_leipzig]="results_person/run_1k_ite0_person/llm_evaluation_pairs/candidate_pairs_from_record_k10.csv,benchmark/persons_lepizig_20241024/1k/record.yml,results_person/run_1k_ite0_person/evaluation_results"
DATASETS[walmart_amazon]="results_walmart-amazon/run_1k_ite0_walmart-amazon/llm_evaluation_pairs/candidate_pairs_from_test_subset_1_k10.csv,benchmark/product_walmart_amazon/1k/test_subset_1.yml,results_walmart-amazon/run_1k_ite0_walmart-amazon/evaluation_results"

# データセットの表示名
declare -A DATASET_NAMES
DATASET_NAMES[bib_kyoto]="Bib Kyoto（書誌データ）"
DATASET_NAMES[music_leipzig]="Music Leipzig（音楽データ）"
DATASET_NAMES[persons_leipzig]="Persons Leipzig（人物データ）"
DATASET_NAMES[walmart_amazon]="Walmart-Amazon（商品データ）"

# === 実行するデータセットの一覧表示 ===
echo "📋 実行するデータセット:"
echo ""

DATASET_COUNT=0
for dataset in "${!DATASETS[@]}"; do
    DATASET_COUNT=$((DATASET_COUNT + 1))
    IFS=',' read -r CSV YML OUTPUT <<< "${DATASETS[$dataset]}"
    
    echo "[$DATASET_COUNT] ${DATASET_NAMES[$dataset]}"
    echo "    CSV: $CSV"
    
    # ペア数を確認
    if [ -f "$CSV" ]; then
        PAIRS=$(tail -n +2 "$CSV" | wc -l)
        echo "    ペア数: $PAIRS"
    else
        echo "    ⚠️  CSVファイルが見つかりません"
    fi
    
    echo "    YML: $YML"
    echo "    出力先: $OUTPUT"
    echo ""
done

echo "=========================================="
echo ""

# === 実行方法の選択 ===
echo "実行方法を選択してください:"
echo "  1) 全データセットを順次実行（自動）"
echo "  2) 特定のデータセットのみ実行（対話的）"
echo "  3) キャンセル"
echo ""

if [ -t 0 ]; then
    read -p "選択 (1-3) [デフォルト: 3]: " choice
    choice=${choice:-3}
else
    choice=3
fi

case $choice in
    1)
        echo "✅ 全データセットを順次実行します"
        SELECTED_DATASETS=("${!DATASETS[@]}")
        ;;
    2)
        echo "実行するデータセットを選択してください（スペース区切りで複数選択可）:"
        echo "  1: Bib Kyoto"
        echo "  2: Music Leipzig"
        echo "  3: Persons Leipzig"
        echo "  4: Walmart-Amazon"
        echo ""
        read -p "選択 (例: 1 3 4): " selections
        
        SELECTED_DATASETS=()
        for num in $selections; do
            case $num in
                1) SELECTED_DATASETS+=("bib_kyoto") ;;
                2) SELECTED_DATASETS+=("music_leipzig") ;;
                3) SELECTED_DATASETS+=("persons_leipzig") ;;
                4) SELECTED_DATASETS+=("walmart_amazon") ;;
                *) echo "無効な選択: $num" ;;
            esac
        done
        
        if [ ${#SELECTED_DATASETS[@]} -eq 0 ]; then
            echo "❌ データセットが選択されていません"
            exit 1
        fi
        ;;
    3|*)
        echo "キャンセルしました"
        exit 0
        ;;
esac

echo ""
echo "=========================================="
echo "  実行開始"
echo "=========================================="
echo ""

# === 各データセットを実行 ===
SUCCESS_COUNT=0
FAIL_COUNT=0
declare -a FAILED_DATASETS

for dataset in "${SELECTED_DATASETS[@]}"; do
    IFS=',' read -r CSV YML OUTPUT <<< "${DATASETS[$dataset]}"
    
    echo ""
    echo "=========================================="
    echo "  実行中: ${DATASET_NAMES[$dataset]}"
    echo "=========================================="
    echo ""
    
    # 出力ディレクトリの作成
    mkdir -p "$OUTPUT"
    
    # ファイル存在確認
    if [ ! -f "$CSV" ]; then
        echo "❌ CSVファイルが見つかりません: $CSV"
        FAIL_COUNT=$((FAIL_COUNT + 1))
        FAILED_DATASETS+=("$dataset (CSV not found)")
        continue
    fi
    
    if [ ! -f "$YML" ]; then
        echo "❌ YMLファイルが見つかりません: $YML"
        FAIL_COUNT=$((FAIL_COUNT + 1))
        FAILED_DATASETS+=("$dataset (YML not found)")
        continue
    fi
    
    # Tmuxセッション名の生成
    SESSION_NAME="llama_${dataset}_$(date +%H%M%S)"
    
    echo "📝 実行設定:"
    echo "  モデル: $MODEL_NAME"
    echo "  CSV: $CSV"
    echo "  YML: $YML"
    echo "  出力先: $OUTPUT"
    echo "  Tmuxセッション: $SESSION_NAME"
    echo ""
    
    # Docker Composeコマンドの構築
    DOCKER_CMD="MODEL_NAME=$MODEL_NAME PAIRS_CSV=$CSV GROUND_TRUTH_YAML=$YML OUTPUT_DIR=$OUTPUT MAX_CONCURRENT=$MAX_CONCURRENT OLLAMA_NUM_PARALLEL=$OLLAMA_NUM_PARALLEL docker-compose -f docker-compose-optimized.yml up --build"
    
    # Tmuxセッションで実行
    if command -v tmux &> /dev/null; then
        tmux new-session -d -s "$SESSION_NAME" bash -c "$DOCKER_CMD"
        echo "✅ Tmuxセッション '$SESSION_NAME' を開始しました"
        echo "   接続: tmux attach -t $SESSION_NAME"
        SUCCESS_COUNT=$((SUCCESS_COUNT + 1))
    else
        echo "❌ Tmuxがインストールされていません"
        FAIL_COUNT=$((FAIL_COUNT + 1))
        FAILED_DATASETS+=("$dataset (tmux not found)")
        continue
    fi
    
    echo ""
    echo "⏳ 次のデータセット実行まで10秒待機..."
    sleep 10
done

echo ""
echo "=========================================="
echo "  実行完了"
echo "=========================================="
echo ""
echo "📊 結果サマリ:"
echo "  成功: $SUCCESS_COUNT データセット"
echo "  失敗: $FAIL_COUNT データセット"
echo ""

if [ ${#FAILED_DATASETS[@]} -gt 0 ]; then
    echo "❌ 失敗したデータセット:"
    for failed in "${FAILED_DATASETS[@]}"; do
        echo "  - $failed"
    done
    echo ""
fi

echo "📝 Tmuxセッション一覧:"
tmux ls 2>/dev/null || echo "  セッションがありません"
echo ""

echo "💡 各セッションへの接続:"
echo "  tmux attach -t llama_<dataset>_XXXXXX"
echo ""
echo "💡 全セッションの確認:"
echo "  tmux ls"
echo ""

