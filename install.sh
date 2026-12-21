#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
base="${XDG_DATA_HOME:-$HOME/.local/share}/plasma/plasmoids"
lib="$HOME/.local/lib/panelscope"
units="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
packages=(org.panelscope.{cpu,memory,network,gpu})

if (( $# > 1 )) || [[ $# == 1 && $1 != --check ]]; then
    echo "Usage: ./install.sh [--check]" >&2
    exit 2
fi
[[ -x /usr/bin/python3 ]] || { echo "Missing /usr/bin/python3" >&2; exit 1; }
/usr/bin/python3 -B -m backend.doctor
if [[ ${1:-} == --check ]]; then exit 0; fi
for id in "${packages[@]}"; do
    if [[ -L "$base/$id" || ( -e "$base/$id" && ! -f "$base/$id/.panelscope" ) ]]; then
        echo "Unmanaged applet already exists at $base/$id" >&2
        exit 1
    fi
done
if [[ -L "$lib" || ( ! -f "$lib/.panelscope" && ( -e "$lib" || -e "$units/panelscope.service" ) ) ]]; then
    echo "Unmanaged PanelScope service or files already exist" >&2
    exit 1
fi
/usr/bin/python3 stage.py "$base"
mkdir -p "$base" "$lib" "$units"
touch "$lib/.panelscope"
install -m644 monitor.py "$lib/"
while IFS= read -r -d "" file; do
    install -Dm644 "$file" "$lib/$file"
done < <(find backend -type f -name "*.py" -print0)
rm -f -- "$lib/gpu.py" "$lib/backend/gpu.py"
install -m644 packaging/panelscope.service "$units/"
systemctl --user daemon-reload
systemctl --user enable panelscope.service
systemctl --user restart panelscope.service
systemctl --user is-active --quiet panelscope.service
install -Dm644 build/stage/locale/zh_CN/LC_MESSAGES/panelscope.mo "${XDG_DATA_HOME:-$HOME/.local/share}/locale/zh_CN/LC_MESSAGES/panelscope.mo"
for id in "${packages[@]}"; do
    src="build/stage/plasma/plasmoids/$id"
    touch "$src/.panelscope"
    cp -a "$src" "$base/"
done
echo "Add PanelScope widgets from the Plasma widget picker. Log out and back in if needed."
