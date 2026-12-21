#!/bin/bash
set -euo pipefail
base="${XDG_DATA_HOME:-$HOME/.local/share}/plasma/plasmoids"
lib="$HOME/.local/lib/panelscope"
units="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
if [[ -L "$lib" || ! -f "$lib/.panelscope" ]]; then
    echo "PanelScope installation marker missing" >&2
    exit 1
fi
systemctl --user disable --now panelscope.service
for id in org.panelscope.{cpu,memory,network,gpu}; do
    if [[ ! -L "$base/$id" && -f "$base/$id/.panelscope" ]]; then
        rm -rf -- "$base/$id"
    fi
done
rm -f -- "${XDG_DATA_HOME:-$HOME/.local/share}/locale/zh_CN/LC_MESSAGES/panelscope.mo"
rm -f -- "$units/panelscope.service" "$lib"/{monitor.py,gpu.py,.panelscope}
rm -f -- "$lib"/__pycache__/{gpu,monitor}.*.pyc
rm -rf -- "$lib/backend"
rmdir --ignore-fail-on-non-empty "$lib/__pycache__" "$lib" 2>/dev/null || true
systemctl --user daemon-reload
echo "PanelScope removed. Saved traffic totals were retained."
