#!/bin/bash
# Docker リソース確認スクリプト

echo "🐳 Docker リソース設定の確認"
echo "================================="

# Docker情報の表示
echo "📊 Docker システム情報:"
docker system info | grep -E "(CPUs|Total Memory|Memory|Kernel Version)"

echo ""
echo "💾 Docker利用可能リソース:"
docker system df

echo ""
echo "🖥️  ホストシステムリソース:"
echo "CPU数: $(nproc)"
echo "総メモリ: $(free -h | awk '/^Mem:/ {print $2}' 2>/dev/null || echo 'N/A (macOS)')"
echo "利用可能メモリ: $(free -h | awk '/^Mem:/ {print $7}' 2>/dev/null || echo 'N/A (macOS)')"

# macOS用のメモリ確認
if [[ "$OSTYPE" == "darwin"* ]]; then
    echo "macOS メモリ情報:"
    vm_stat | head -5
fi

echo ""
echo "🔧 Docker Desktop設定確認 (macOS):"
if [[ "$OSTYPE" == "darwin"* ]]; then
    echo "Docker Desktop設定ファイル:"
    if [ -f "$HOME/.docker/daemon.json" ]; then
        echo "daemon.json が存在します:"
        cat "$HOME/.docker/daemon.json"
    else
        echo "daemon.json が見つかりません（デフォルト設定）"
    fi
fi

echo ""
echo "📈 推奨設定:"
echo "- CPU: 最低4コア、推奨8コア以上"
echo "- メモリ: 最低8GB、推奨16GB以上"  
echo "- ディスク: 最低20GB、推奨50GB以上"

echo ""
echo "⚙️  Docker Desktop設定変更方法 (macOS):"
echo "1. Docker Desktop を開く"
echo "2. Settings (歯車アイコン) をクリック"
echo "3. Resources > Advanced で以下を設定:"
echo "   - CPUs: 8 (または利用可能な最大値)"
echo "   - Memory: 16GB (または利用可能な最大値)"
echo "   - Swap: 2GB"
echo "   - Disk image size: 100GB"
