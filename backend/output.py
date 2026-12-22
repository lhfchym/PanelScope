# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Publish complete, private exports without replacing an existing path."""
import errno
import os
from pathlib import Path
from secrets import token_hex
from tempfile import NamedTemporaryFile


def publish(source, path):
    try:
        os.link(source, path)
    except OSError as error:
        if error.errno not in (errno.EOPNOTSUPP, errno.EPERM, errno.ENOSYS, errno.EMLINK):
            raise
        # Linux supports no-replace renames on filesystems without hard
        # links (including removable media). Never fall back to os.replace.
        import ctypes
        libc = ctypes.CDLL(None, use_errno=True)
        if not hasattr(libc, "renameat2"):
            raise
        at_fdcwd, rename_noreplace = -100, 1
        if libc.renameat2(at_fdcwd, os.fsencode(source), at_fdcwd, os.fsencode(path), rename_noreplace):
            code = ctypes.get_errno()
            raise OSError(code, os.strerror(code), path) from error


def write_new(path: Path, data: bytes):
    stream = NamedTemporaryFile(dir=path.parent, prefix=".panelscope-", delete=False)
    try:
        with stream:
            stream.write(data)
        # An atomic, no-replace operation even if another writer won the race.
        publish(stream.name, path)
    finally:
        Path(stream.name).unlink(missing_ok=True)


def write_report(path, prefix, data):
    if path is None:
        Path("build").mkdir(exist_ok=True)
        path = Path("build") / f"{prefix}-{token_hex(8)}.json"
    write_new(path, data)
    return path.absolute()
