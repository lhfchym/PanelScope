#!/bin/bash
# Use a temporary checkout so a developer's active test desktop stays untouched.
set -euo pipefail
cd "$(dirname "$0")/.."
exec /usr/bin/python3 tests/desktop_smoke.py
