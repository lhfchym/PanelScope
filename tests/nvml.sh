#!/bin/bash
# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

# Optional integration test with a real nvidia-ml-py binding and a disposable fake driver.
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cc -shared -fPIC -O2 tests/nvml_stub.c -o "$tmp/libnvidia-ml.so.1"
LD_LIBRARY_PATH="$tmp" /usr/bin/python3 - <<'PY'
import pynvml
from backend.gpu_backends import GPUDevices, nvidia
pool = GPUDevices.discover([("nvidia", lambda: nvidia.detect(pynvml))])
try:
    pool.tick()
    assert list(pool.cards) == ["0000:01:00.0", "0000:0a:00.0"]
    detail = pool.snapshot("gpu:0000:0a:00.0", str)
    assert detail["history"] == [[57, 25]] and detail["watts"] == 65.2
    assert detail["rows"] == [("67", 67, 25, 2000), ("88", 88, None, 340)]
    assert detail["engines"] == [("enc", 13)]
    assert detail["fan"] is None and detail["coreMHz"] == 1420
    print("NVML binding, dual PCI devices, units and old process ABI passed")
finally:
    pool.close()
PY
