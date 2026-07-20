#!/usr/bin/env bash
set -euo pipefail

python3 -m PyInstaller --onefile --windowed --paths src --name mrk-uploader main.py
