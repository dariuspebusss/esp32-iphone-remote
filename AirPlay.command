#!/bin/bash
# Optional receiver for Apple Silicon. Only compile here. Start it explicitly in the GUI.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/opt/miniconda3/bin:$HOME/miniforge3/bin:$HOME/miniconda3/bin:$PATH"
[[ "$(uname -sm)" == "Darwin arm64" ]] || { echo "Receiver build targets Apple Silicon"; exit 1; }
for tool in git brew xcrun conda; do
    command -v "$tool" >/dev/null || { echo "Missing $tool. See docs/SCREEN.md."; exit 1; }
done
mkdir -p .airplay .tools
cd .airplay
if [[ ! -d UxPlay/.git ]]; then
    git clone --branch v1.73.7 --depth=1 https://github.com/FDH2/UxPlay.git UxPlay
fi
[[ "$(git -C UxPlay rev-parse HEAD)" == df67c212a433cf6dda3676dd40c097900d24e645 ]] ||
    { echo "Unexpected UxPlay version"; exit 1; }
plist="$(brew --prefix libplist)"
ssl="$(brew --prefix openssl@3)"
[[ -f "$plist/lib/libplist-2.0.a" && -f "$ssl/lib/libcrypto.a" ]] ||
    { echo "Run brew install libplist openssl@3"; exit 1; }
gst="${E32_GST_ROOT:-$(cd ../.tools && pwd)/gst}"
if [[ ! -x "$gst/bin/gst-inspect-1.0" ]]; then
    conda create --prefix "$gst" -y --override-channels -c conda-forge 'cmake>=3.24,<4' pkg-config zlib \
        gstreamer gst-plugins-base gst-plugins-good gst-plugins-bad gst-libav
fi
export PATH="$gst/bin:$PATH" PKG_CONFIG_LIBDIR="$gst/lib/pkgconfig:$gst/share/pkgconfig"
mkdir -p plugins
for name in app applemedia audioconvert audioparsers audioresample autodetect coreelements jpeg jpegformat libav multipart playback rtp typefindfunctions videoconvertscale videocrop videofilter videoparsersbad videorate videotestsrc y4m; do
    file="$gst/lib/gstreamer-1.0/libgst$name.dylib"
    [[ -f "$file" ]] || { echo "Missing $file"; exit 1; }
    ln -sfn "$file" plugins/
done
pkg="$gst/bin/pkg-config"
[[ ! -x "$pkg.bin" ]] || pkg="$pkg.bin"
cmake --fresh -S UxPlay -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH="$gst;$plist;$ssl" \
    -DCMAKE_BUILD_RPATH="$gst/lib" -DCMAKE_OSX_SYSROOT="$(xcrun --sdk macosx --show-sdk-path)" \
    -DOPENSSL_ROOT_DIR="$ssl" -DLIBPLIST="$plist/lib/libplist-2.0.a" \
    -DLIBCRYPTO="$ssl/lib/libcrypto.a" -DPKG_CONFIG_EXECUTABLE="$pkg"
cmake --build build --parallel 4
cd ..
E32_GST_ROOT="$gst" .venv/bin/python -m examples.receiver_check
echo "Ready. Choose AirPlay in Remote.command."
