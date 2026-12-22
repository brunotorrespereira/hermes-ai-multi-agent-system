#!/bin/sh
# Idempotent restore from a verified backup directory. Sanitized example.
# Origin: HERMES rollback scripts (one per change package). [ADAPTED] generic.
#
# Usage: DATA=/data sh rollback.sh <backup-dir> <relative-path>...
#   Without paths: restores every file listed in the backup's SHA256SUMS.
# Exit: 0 restored and verified | 1 aborted or incomplete (agent left PAUSED)
set -u
RUN=${RUN:-}
DATA=${DATA:?set DATA}
B=${1:?backup directory}; shift

# 1. The backup itself must be intact before we trust it
$RUN sh -c "cd '$B' && sha256sum -c --quiet SHA256SUMS" || { echo "ABORTED: backup missing or altered: $B"; exit 1; }
FILES=$*
[ -n "$FILES" ] || FILES=$($RUN sh -c "cd '$B' && sed 's/^[0-9a-f]*  \.\{0,1\}\/\{0,1\}//' SHA256SUMS")

# 2. Pause; remember whether the agent was active
WAS_ACTIVE=0
if ! $RUN test -f "$DATA/ESTOP"; then WAS_ACTIVE=1; $RUN hermes pause --reason rollback >/dev/null 2>&1; fi
$RUN test -f "$DATA/ESTOP" || { echo "ABORTED: could not pause"; exit 1; }

# 3. Restore each file only if it differs (idempotent); preserve mode via copy-then-move
FAIL=0
for f in $FILES; do
  src="$B/$f"; dst="$DATA/$f"
  if $RUN cmp -s "$src" "$dst"; then echo "  ok    $f already equal to backup"; continue; fi
  if $RUN sh -c "cp -p '$src' '$dst.rb' && mv '$dst.rb' '$dst'" && $RUN cmp -s "$src" "$dst"; then
    echo "  ok    $f restored"
  else
    echo "  ERROR $f"; FAIL=1
  fi
done
# [OMITTED] Production rollbacks also remove files the change had ADDED (e.g. a new hook script)
# and restore the hook consent allowlist, so the gateway unregisters the hook without a restart.

[ $FAIL = 0 ] || { echo "ROLLBACK INCOMPLETE: agent REMAINS PAUSED"; exit 1; }

# 4. Resume only if it was active before
[ $WAS_ACTIVE = 1 ] && $RUN hermes resume >/dev/null 2>&1
echo "OK: rollback complete from $B"
