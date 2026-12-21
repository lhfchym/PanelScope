#!/bin/bash
# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

set -euo pipefail
cd "$(dirname "$0")"
/usr/bin/python3 -B packaging/manage.py uninstall
echo "PanelScope removed. Saved traffic totals were retained."
