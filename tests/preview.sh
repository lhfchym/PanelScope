#!/bin/bash
# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

set -euo pipefail
export QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software
export PYTHONPATH="$PWD"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
dbus-run-session -- /usr/bin/python3 tests/widget_state.py
if ! dbus-run-session -- /usr/bin/python3 tests/preview_ui.py 2>"$tmp/preview.log"; then
    cat "$tmp/preview.log" >&2
    exit 1
fi
cat "$tmp/preview.log" >&2
if grep -Fq 'Cannot filter events for objects in a different thread' "$tmp/preview.log"; then
    echo "Preview installed an event filter on the wrong thread" >&2
    exit 1
fi
./dev.sh preview all --mock-gpu intel --scenario memory-full --panel-height 36 \
    --theme dark --expand --screenshot "$tmp/snapshot.png"
test -s "$tmp/snapshot.png"

# A file appearing after argument parsing must also be protected.
./dev.sh preview cpu --mock --screenshot "$tmp/late.png" 2>"$tmp/late.log" &
writer=$!
sleep 1
(set -C; echo preserved >"$tmp/late.png")
if wait "$writer"; then exit 1; fi
grep -qx preserved "$tmp/late.png"
grep -q "Could not save screenshot" "$tmp/late.log"

# Replay goes through the same service and widgets, without querying host GPUs.
PYTHONPATH="$PWD:$PWD/tests" /usr/bin/python3 - "$tmp/gpu.json" <<'PY'
from pathlib import Path
import sys
from test_gpu_trace import fixture
from tools.gpu_trace import save
save(fixture(), Path(sys.argv[1]))
PY
./dev.sh preview gpu --replay "$tmp/gpu.json" --expand --screenshot "$tmp/replay.png"
test -s "$tmp/replay.png"
