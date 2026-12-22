#!/bin/bash
# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

set -euo pipefail
cd "$(dirname "$0")"
base="${XDG_DATA_HOME:-$HOME/.local/share}/plasma/plasmoids"

if (( $# > 1 )) || [[ $# == 1 && $1 != --check && $1 != --repair-legacy ]]; then
    echo "Usage: ./install.sh [--check | --repair-legacy]" >&2
    exit 2
fi
[[ -x /usr/bin/python3 ]] || { echo "Missing /usr/bin/python3" >&2; exit 1; }
/usr/bin/python3 -B -m backend.doctor
if [[ ${1:-} == --check ]]; then exit 0; fi
/usr/bin/python3 -B stage.py "$base"
/usr/bin/python3 -B packaging/manage.py install "$@"
echo "Add PanelScope widgets from the Plasma widget picker. Log out and back in if needed."
