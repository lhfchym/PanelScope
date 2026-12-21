#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
/usr/bin/python3 -B packaging/manage.py uninstall
echo "PanelScope removed. Saved traffic totals were retained."
