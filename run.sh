#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -x .venv/bin/python ]]; then
  echo '请先创建 Python 3.10+ 虚拟环境，并安装 requirements.txt 中的依赖。'
  exit 1
fi
exec .venv/bin/python app.py "$@"
