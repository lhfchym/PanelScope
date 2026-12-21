#!/bin/bash
# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

set -eu
mkdir -p build
if [[ ${1:-} != --isolated ]]; then
    export XDG_STATE_HOME="$PWD/build/checkstate"
    exec dbus-run-session -- bash "$0" --isolated
fi
/usr/bin/python3 monitor.py >build/test-monitor.log 2>&1 &
svc=$!
trap 'kill "$svc" 2>/dev/null || true' EXIT
python3 -c 'from pathlib import Path; from stage import translations; translations(Path("build/checkdata"))'
export LANGUAGE=zh_CN LC_ALL=zh_CN.UTF-8 XDG_DATA_DIRS="$PWD/build/checkdata:${XDG_DATA_DIRS:-/usr/local/share:/usr/share}"
g++ tests/view.cpp -o build/view $(pkg-config --libs --cflags Qt6Quick Qt6Test)
export QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software
build/view tests/CompactTest.qml compact 700 build/compact.png
build/view tests/MeterTest.qml meters 800 build/meters.png
build/view tests/ReadoutTest.qml readouts 750 build/readouts.png
build/view tests/GpuReadoutTest.qml gpu-readouts 800 build/gpu-readouts.png
build/view tests/TrendTest.qml trend 900
build/view tests/TrendTest.qml trend-live 2600 build/gpu-trend.png
for scale in 1 1.25 1.5; do
    QT_SCALE_FACTOR="$scale" build/view tests/PanelTest.qml panel 550 "build/panel-$scale.png"
done
pids=()
for view in net ram:group cpu:cores gpu; do
    build/view tests/Test.qml "$view" 3350 "build/${view%:*}.png" &
    pids+=($!)
done
for pid in "${pids[@]}"; do wait "$pid"; done
