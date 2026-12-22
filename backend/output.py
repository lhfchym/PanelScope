# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Publish complete, private exports without replacing an existing path."""
import os
from pathlib import Path
from secrets import token_hex
from tempfile import NamedTemporaryFile


def write_new(path: Path, data: bytes):
    stream = NamedTemporaryFile(dir=path.parent, prefix=".panelscope-", delete=False)
    try:
        with stream:
            stream.write(data)
        # An atomic, no-replace operation even if another writer won the race.
        os.link(stream.name, path)
    finally:
        Path(stream.name).unlink(missing_ok=True)


def write_report(path, prefix, data):
    if path is None:
        Path("build").mkdir(exist_ok=True)
        path = Path("build") / f"{prefix}-{token_hex(8)}.json"
    write_new(path, data)
    return path.absolute()
