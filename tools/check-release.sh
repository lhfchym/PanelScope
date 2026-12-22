#!/bin/bash
# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

# Run the release checks against a fresh extraction, including on repeat runs.
set -euo pipefail
cd "$(dirname "$0")/.."
usage="Usage: ./dev.sh check-release [--require-nvml]"
if [[ $# == 1 && $1 == --help ]]; then echo "$usage"; exit 0; fi
if (( $# > 1 )) || [[ $# == 1 && $1 != --require-nvml ]]; then
    echo "$usage" >&2
    exit 2
fi
if (( EUID == 0 )); then
    echo "Run as an ordinary user in a Plasma session." >&2
    exit 1
fi
ulimit -c 0
# Only the optional binding check needs a custom Python search path.
binding_path="${PYTHONPATH:-}"
unset PYTHONPATH PYTHONOPTIMIZE
release=$(./dev.sh package)
commit=$(basename "$release")
version=$(basename "$(dirname "$release")")
name="PanelScope-$version"
mkdir -p build/release-checks
logs=$(mktemp -d "$PWD/build/release-checks/$commit.XXXXXXXX")
work=$(mktemp -d /tmp/panelscope-check.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT

record_result() {
    printf '%s\n' "$*" | tee -a "$logs/summary.log"
}

run_release_check() {
    local step="$1"
    shift
    echo "Running $step"
    if "$@" >"$logs/$step.log" 2>&1; then
        record_result "PASS $step"
    else
        record_result "FAIL $step"
        tail -n 30 "$logs/$step.log" >&2
        exit 1
    fi
}

record_result "Source $commit"
record_result "Artifacts $release"
record_result "Logs $logs"
run_release_check whitespace git show --check --format= "$commit"
cd "$release"
run_release_check checksums sha256sum --strict --check SHA256SUMS
tee -a "$logs/summary.log" < SHA256SUMS
run_release_check unpack tar -xzf "$name.tar.gz" -C "$work"
cd "$work/$name"
run_release_check version ./dev.sh --version
run_release_check version-match grep -Fx "PanelScope $version" "$logs/version.log"
run_release_check dependencies ./install.sh --check
run_release_check diagnostics ./dev.sh diagnose
run_release_check unit /usr/bin/python3 -m unittest discover -s tests
grep -E '^Ran [1-9][0-9]* tests? in ' "$logs/unit.log" | tee -a "$logs/summary.log"
run_release_check ranking node tests/ranking.cjs
if [[ $# == 1 ]] || PYTHONPATH="$binding_path" /usr/bin/python3 -c \
    'import importlib.util, sys; sys.exit(importlib.util.find_spec("pynvml") is None)'; then
    run_release_check nvml env PYTHONPATH="$binding_path" bash tests/nvml.sh
else
    record_result "SKIP nvml (optional pynvml binding missing)"
fi
# The installer test stubs systemctl. All Plasma sessions use headless Bubblewrap.
run_release_check install bash tests/install.sh
run_release_check qml bash tests/check.sh
run_release_check preview bash tests/preview.sh
run_release_check desktop bash tests/load.sh
run_release_check vertical /usr/bin/python3 tests/panel_smoke.py
run_release_check configuration env LANG=zh_CN.UTF-8 LANGUAGE=zh_CN /usr/bin/python3 tests/config_smoke.py
run_release_check english env LANG=en_US.UTF-8 LANGUAGE=en_US /usr/bin/python3 tests/config_smoke.py gpu
run_release_check upgrade /usr/bin/python3 tests/readout_upgrade.py
run_release_check transfer /usr/bin/python3 tests/transfer_smoke.py
record_result "Finished $name"
