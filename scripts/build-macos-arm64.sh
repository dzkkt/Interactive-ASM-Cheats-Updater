#!/usr/bin/env bash
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
source_dir="$root/Interactive ASM Cheats Updater"
build_dir="$root/build/macos-arm64"
venv="$build_dir/venv"

python3 - <<'PY'
import platform
import sys
import tkinter

if sys.platform != 'darwin' or platform.machine() != 'arm64':
    sys.exit('Use a native arm64 Python with Tk on Apple Silicon (not under Rosetta).')
PY

python3 -m venv "$venv"
python="$venv/bin/python"
export PIP_CACHE_DIR="$build_dir/pip-cache"
export PYINSTALLER_CONFIG_DIR="$build_dir/cache"

# Keystone 0.9.2 has no Apple Silicon wheel and its CMake files require CMake 3.
"$python" -m pip install 'cmake<4' Pillow
cmake_bin=$("$python" -c 'from cmake import CMAKE_BIN_DIR; print(CMAKE_BIN_DIR)')
PATH="$cmake_bin:$PATH" "$python" -m pip install --no-binary keystone-engine -r "$source_dir/requirements.txt"

"$python" -m PyInstaller --noconfirm --clean \
    --name 'Interactive ASM Cheats Updater' --windowed --onedir --target-arch arm64 \
    --icon "$source_dir/xcw.ico" --collect-binaries keystone \
    --distpath "$root/dist" --workpath "$build_dir/work" --specpath "$build_dir" \
    "$source_dir/__main__.py"
