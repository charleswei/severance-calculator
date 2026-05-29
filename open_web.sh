#!/bin/bash
# 在浏览器中打开计算器（无需 Homebrew / Tk）
DIR="$(cd "$(dirname "$0")" && pwd)"
PORT="${PORT:-8765}"
URL="http://127.0.0.1:${PORT}/web/index.html"

cd "$DIR"
echo "启动本地服务: $URL"
echo "按 Ctrl+C 停止"

if command -v open >/dev/null 2>&1; then
  (sleep 0.8 && open "$URL") &
fi

exec python3 -m http.server "$PORT" --bind 127.0.0.1
