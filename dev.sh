#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ${1:-} != preview ]]; then
    echo "Usage: ./dev.sh preview [gpu|cpu|memory|network|all] [--mock] [--help]"
    [[ ${1:-} == --help ]]
    exit
fi
shift
exec dbus-run-session -- /usr/bin/python3 -m tools.preview "$@"
