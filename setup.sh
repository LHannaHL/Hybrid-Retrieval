#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -x .venv/bin/python ]]; then
  python3 -c 'import sys; assert sys.version_info >= (3,10), "需要 Python 3.10 或更高版本"'
  python3 -m venv .venv
fi
.venv/bin/python -m pip install --timeout 120 --retries 3 -r requirements.txt
exec .venv/bin/python -m algosearch.prepare
