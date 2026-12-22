#!/bin/sh
# Timestamped, verified backup of selected files. Sanitized example.
# Origin: backup step shared by HERMES installers. [ADAPTED] paths via env, runs locally.
#
# Usage: DATA=/data TAG=change-x sh backup.sh file1 file2 ...   (paths relative to $DATA)
# Prints the backup directory on success. Exit 0 ok | 1 failure.
set -eu
DATA=${DATA:?set DATA}
TAG=${TAG:?set TAG}
[ $# -gt 0 ] || { echo "usage: DATA=... TAG=... sh backup.sh <files...>" >&2; exit 1; }

B="$DATA/backup-$(date +%Y%m%d-%H%M%S)-$TAG"
umask 077                                      # backups may contain secrets: owner-only
mkdir "$B"                                     # fails if it already exists: never overwrite a backup

for f in "$@"; do
  case "$f" in /*|*..*) echo "refusing path: $f" >&2; exit 1;; esac
  mkdir -p "$B/$(dirname "$f")"
  cp -p "$DATA/$f" "$B/$f"
  cmp -s "$DATA/$f" "$B/$f" || { echo "copy mismatch: $f" >&2; exit 1; }
done

# SQLite databases must not be copied with cp while in use: use sqlite_backup.py instead, e.g.
#   python3 sqlite_backup.py "$DATA/kanban.db" "$B/kanban.db"

(cd "$B" && find . -type f ! -name SHA256SUMS -exec sha256sum {} + > SHA256SUMS)
(cd "$B" && sha256sum -c --quiet SHA256SUMS)   # verify immediately
echo "$B"
