#!/bin/bash
# New board only. No shell substitution of user input.
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -x .venv/bin/python ]]; then bash Install.command; fi
echo "For a NEW ESP32-S3 N16R8 only. Connect the COM port. Close serial monitors."
port="$(.venv/bin/python -c 'from e32.serial import choose; print(choose())')"
echo "Selected $port. Building the firmware now…"
bash firmware.sh build
bash firmware.sh flash "$port"
echo "In iPhone Bluetooth settings, pair E32 Touch XR."
