#!/bin/bash
# 命令行一键计算：./calc.sh 北京 10000 10 [社平月工资]
DIR="$(cd "$(dirname "$0")" && pwd)"
if [ $# -ge 3 ]; then
  exec python3 "$DIR/app.py" --cli "$@"
fi
exec python3 "$DIR/app.py" --cli
