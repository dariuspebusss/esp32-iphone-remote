#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -x .venv/bin/python ]]; then bash Install.command; fi
exec .venv/bin/python -m e32 gui
