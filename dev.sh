#!/bin/bash
# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

set -euo pipefail
cd "$(dirname "$0")"
case ${1:---help} in
    --version)
        exec /usr/bin/python3 -B -c 'from backend import __version__; print("PanelScope", __version__)' ;;
    package)
        shift
        exec /usr/bin/python3 -B -m tools.release "$@" ;;
    check-release)
        shift
        exec bash tools/check-release.sh "$@" ;;
    diagnose)
        shift
        exec /usr/bin/python3 -B -m backend.diagnostics "$@" ;;
    gpu-capture)
        shift
        exec /usr/bin/python3 -B -m tools.gpu_trace "$@" ;;
    benchmark)
        shift
        exec dbus-run-session -- /usr/bin/python3 -m tools.benchmark "$@" ;;
    preview)
        shift
        exec dbus-run-session -- /usr/bin/python3 -m tools.preview "$@" ;;
    desktop|status|reload|stop|reset)
        exec /usr/bin/python3 -m tools.desktop "$@" ;;
    -h|--help)
        echo "Usage: ./dev.sh --version"
        echo "       ./dev.sh preview [gpu|cpu|memory|network|all] [--mock] [--help]"
        echo "       ./dev.sh gpu-capture [--samples 10] [--output FILE]"
        echo "       ./dev.sh preview gpu --replay FILE [--device 0] [--expand]"
        echo "       ./dev.sh package"
        echo "       ./dev.sh check-release [--require-nvml]"
        echo "       ./dev.sh diagnose [--output FILE]"
        echo "       ./dev.sh benchmark [--seconds 15] [--copies 1] [--details]"
        echo "       ./dev.sh desktop [--mock] [--headless] [--help]"
        echo "       ./dev.sh status | reload | stop | reset" ;;
    *) echo "Unknown command. Run ./dev.sh --help" >&2; exit 2 ;;
esac
