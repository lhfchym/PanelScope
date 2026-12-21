#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
case ${1:---help} in
    diagnose)
        shift
        exec /usr/bin/python3 -B -m backend.diagnostics "$@" ;;
    benchmark)
        shift
        exec dbus-run-session -- /usr/bin/python3 -m tools.benchmark "$@" ;;
    preview)
        shift
        exec dbus-run-session -- /usr/bin/python3 -m tools.preview "$@" ;;
    desktop|status|reload|stop|reset)
        exec /usr/bin/python3 -m tools.desktop "$@" ;;
    -h|--help)
        echo "Usage: ./dev.sh preview [gpu|cpu|memory|network|all] [--mock] [--help]"
        echo "       ./dev.sh diagnose [--output FILE]"
        echo "       ./dev.sh benchmark [--seconds 15] [--copies 1] [--details]"
        echo "       ./dev.sh desktop [--mock] [--headless] [--help]"
        echo "       ./dev.sh status | reload | stop | reset" ;;
    *) echo "Unknown command. Run ./dev.sh --help" >&2; exit 2 ;;
esac
