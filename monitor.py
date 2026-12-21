#!/usr/bin/python3
# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Start the PanelScope user service."""
from backend.collector import Collector
from backend.service import serve

if __name__ == "__main__":
    serve(Collector())
