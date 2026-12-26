#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
export PATH="/Library/Frameworks/Python.framework/Versions/3.13/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
if ! python3.13 -c 'import tkinter' 2>/dev/null; then
    echo "Install the macOS Python 3.13 installer from python.org with Tcl/Tk, then reopen Install.command."
    exit 1
fi
python3.13 -m venv .venv
.venv/bin/python -m pip install --disable-pip-version-check -r requirements.txt
.venv/bin/python -m pip check
.venv/bin/python -m unittest discover -s tests
echo "Ready. Open Remote.command to try the offline demo."
