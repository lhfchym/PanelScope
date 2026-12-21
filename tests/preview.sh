#!/bin/bash
set -euo pipefail
export QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software
export PYTHONPATH="$PWD"
dbus-run-session -- /usr/bin/python3 tests/preview_ui.py
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
./dev.sh preview all --mock-gpu intel --scenario memory-full --panel-height 36 \
    --theme dark --expand --screenshot "$tmp/snapshot.png"
test -s "$tmp/snapshot.png"
