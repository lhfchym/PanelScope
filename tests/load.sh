#!/bin/bash
set -eu
export XDG_DATA_HOME="$PWD/build/stage" XDG_CONFIG_HOME="$PWD/build/testconfig" XDG_STATE_HOME="$PWD/build/teststate" XDG_CACHE_HOME="$PWD/build/testcache" XDG_RUNTIME_DIR="$PWD/build/run"
mkdir -p "$XDG_CONFIG_HOME" "$XDG_STATE_HOME" "$XDG_CACHE_HOME"
mkdir -m 700 -p "$XDG_RUNTIME_DIR"
unset DISPLAY WAYLAND_DISPLAY SESSION_MANAGER
export QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software
dbus-run-session -- bash -ec '
    kwin_wayland --virtual --no-lockscreen --no-global-shortcuts --no-kactivities --socket panelscope-test-$$ >build/kwin.log 2>&1 &
    wm=$!
    /usr/bin/python3 monitor.py >build/probe.log 2>&1 &
    svc=$!
    trap "kill $wm $svc 2>/dev/null || true" EXIT
    export WAYLAND_DISPLAY=panelscope-test-$$
    for n in {1..35}; do [ ! -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" ] || break; sleep .2; done
    export QT_QPA_PLATFORM=wayland
    dbus-update-activation-environment WAYLAND_DISPLAY QT_QPA_PLATFORM
    for id in org.panelscope.{gpu,network,cpu,memory}; do
        status=0
        timeout 4 plasmawindowed "$id" >"build/${id}.log" 2>&1 || status=$?
        head -30 "build/${id}.log"
        [ "$status" = 124 ] || exit 1
        if grep -Eq "error when loading applet|ReferenceError|TypeError|is not ready|Binding loop|Unable to assign|is not installed" "build/${id}.log"; then exit 1; fi
    done'
