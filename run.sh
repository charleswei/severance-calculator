#!/bin/bash
# 优先使用带新版 Tk 的 Homebrew Python，避免 macOS 系统 Tk 按钮无响应。
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"

for PY in \
  /opt/homebrew/bin/python3.13 \
  /opt/homebrew/bin/python3.12 \
  /opt/homebrew/bin/python3.11 \
  /usr/local/bin/python3.12 \
  /usr/local/bin/python3.11; do
  if [ -x "$PY" ]; then
    exec "$PY" "$DIR/app.py" "$@"
  fi
done

echo "未找到 Homebrew Python，使用系统 python3（若界面异常请执行: brew install python-tk@3.12）" >&2
exec python3 "$DIR/app.py" "$@"
