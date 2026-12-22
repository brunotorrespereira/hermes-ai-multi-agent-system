#!/usr/bin/env python3
"""Consistent backup of a live SQLite database (e.g. the Hermes Kanban board).

Origin: HERMES board-maintenance scripts. [ADAPTED] into a standalone tool.

Copying a WAL-mode database file with `cp` while the gateway writes to it can produce a torn copy.
The online backup API takes a transactionally consistent snapshot; `integrity_check` proves it.

Usage: sqlite_backup.py <source.db> <dest.db>
Exit:  0 ok | 1 failure (destination removed)
"""
import os
import sqlite3
import sys


def backup(src, dst):
    if os.path.exists(dst):
        raise SystemExit(f"refusing to overwrite {dst}")
    old_umask = os.umask(0o077)           # backup may contain sensitive state: owner-only
    try:
        source = sqlite3.connect(f"file:{src}?mode=ro", uri=True, timeout=10)
        dest = sqlite3.connect(dst)
        try:
            source.backup(dest)           # page-by-page consistent snapshot
        finally:
            dest.close()
            source.close()
    finally:
        os.umask(old_umask)
    check = sqlite3.connect(f"file:{dst}?mode=ro", uri=True).execute("pragma integrity_check").fetchone()[0]
    if check != "ok":
        os.remove(dst)
        raise SystemExit(f"integrity_check failed: {check}")
    return check


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    try:
        print("backup ok, integrity:", backup(sys.argv[1], sys.argv[2]))
    except SystemExit:
        raise
    except Exception as e:
        if os.path.exists(sys.argv[2]):
            os.remove(sys.argv[2])
        raise SystemExit(f"backup failed: {type(e).__name__}")
