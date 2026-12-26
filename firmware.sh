#!/bin/bash
# Keep the entire Arduino installation local to this checkout.
set -euo pipefail
cd "$(dirname "$0")"
umask 077
root="$PWD/.tools"
mkdir -p "$root"/{arduino,downloads,sketchbook}
export ARDUINO_DIRECTORIES_DATA="$root/arduino"
export ARDUINO_DIRECTORIES_DOWNLOADS="$root/downloads"
export ARDUINO_DIRECTORIES_USER="$root/sketchbook"
index=https://espressif.github.io/arduino-esp32/package_esp32_index.json
fqbn="esp32:esp32:esp32s3:USBMode=default,CDCOnBoot=default,FlashMode=dio,FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,PSRAM=opi"
cli="$root/arduino-cli"
if [[ ! -x "$cli" ]]; then
    case "$(uname -sm)" in
        "Darwin arm64") platform=macOS_ARM64 ;;
        "Darwin x86_64") platform=macOS_64bit ;;
        *) echo "Use the Arduino IDE instructions for non-Mac hosts."; exit 1 ;;
    esac
    v=1.6.1
    url="https://github.com/arduino/arduino-cli/releases/download/v$v"
    asset="arduino-cli_${v}_$platform.tar.gz"
    (
        cd "$root"
        curl -fLsS --retry 3 "$url/$asset" -o "$asset"
        curl -fLsS --retry 3 "$url/$v-checksums.txt" -o sums
        grep -F "  $asset" sums | shasum -a 256 -c -
        tar -xzf "$asset" arduino-cli
    )
fi
case "${1:-build}" in
    build)
        if [[ ! -f "$root/ready-3.3.12-2.6.1" ]]; then
            "$cli" core update-index --additional-urls "$index"
            "$cli" core install esp32:esp32@3.3.12 --additional-urls "$index"
            "$cli" lib install "NimBLE-Arduino@2.6.1"
            touch "$root/ready-3.3.12-2.6.1"
        fi
        "$cli" compile --jobs 4 --fqbn "$fqbn" --output-dir "$root/output" firmware/TouchXR
        ;;
    flash)
        [[ $# == 2 && -c "$2" && "$2" == /dev/cu.* && -s "$root/output/TouchXR.ino.bin" ]] ||
            { echo 'Build first. Then use bash firmware.sh flash /dev/cu.YOUR_BOARD'; exit 1; }
        .venv/bin/python -m e32 check-port "$2"
        echo "This will replace firmware on $2. Do not use on an existing dual-boot board."
        read -r -p "Type FLASH for this new ESP32-S3 N16R8: " confirm
        [[ "$confirm" == FLASH ]] || exit 1
        "$cli" upload --fqbn "$fqbn" --port "$2" --input-dir "$root/output" firmware/TouchXR
        ;;
    *) echo "Usage: bash firmware.sh [build | flash PORT]"; exit 1 ;;
esac
