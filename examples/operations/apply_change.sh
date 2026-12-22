#!/bin/sh
# Guarded installer template. Sanitized example.
# Origin: HERMES installers (e.g. the K4 hook package). [ADAPTED] generic; [SIMPLIFIED] checks.
#
# Replaces ONE target file with a new version, the way every production change was applied.
#   PKG     directory with the new file and the test script
#   TARGET  file to replace (absolute path inside the runtime)
#   NEW     file name inside $PKG
#   NEW_SHA expected sha256 of the new file (package integrity)
#   OLD_SHA expected sha256 of the currently installed file (proves the starting state)
#   RUN     how to execute commands in the runtime; default runs locally.
#           Production: RUN="docker exec -u root <container>" (agent CLI calls use -u hermes)
#
# Exit: 0 applied+validated | 1 aborted, nothing changed | 3 failed, rollback OK | 4 rollback FAILED (paused)
set -u
: "${PKG:?}" "${TARGET:?}" "${NEW:?}" "${NEW_SHA:?}" "${OLD_SHA:?}"
RUN=${RUN:-}
DATA=${DATA:-/data}
sha() { $RUN sh -c "sha256sum < '$1'" | cut -d' ' -f1; }
abort() { echo "ABORTED: $1 (nothing changed)"; exit 1; }

# ---------- 0. pre-conditions: nothing is modified before this block passes
[ "$(sha256sum < "$PKG/$NEW" | cut -d' ' -f1)" = "$NEW_SHA" ] || abort "package file hash differs"
[ "$(sha "$TARGET")" = "$OLD_SHA" ] || abort "installed file is not the expected version"
OPEN=$($RUN python3 -I -c "import sqlite3;print(sqlite3.connect('file:$DATA/kanban.db?mode=ro',uri=True)\
.execute(\"select count(*) from tasks where status not in ('done','archived')\").fetchone()[0])") \
  || abort "cannot read the board"
[ "$OPEN" = 0 ] || abort "$OPEN open card(s): apply only with no analysis in progress"
# [SIMPLIFIED] Production also fingerprints every file that must NOT change (other configs, SOULs,
# skills, MCP servers, hook allowlists) and the board state, and compares them at the end.

# ---------- 1. pause dispatch (gateway stays up)
WAS_ACTIVE=0
if ! $RUN test -f "$DATA/ESTOP"; then WAS_ACTIVE=1; $RUN hermes pause --reason "apply $NEW" >/dev/null 2>&1; fi
$RUN test -f "$DATA/ESTOP" || abort "could not pause"
resume() { [ $WAS_ACTIVE = 1 ] && $RUN hermes resume >/dev/null 2>&1; }

# ---------- 2. test the NEW version in the real runtime, on a temporary copy
T=$($RUN mktemp -d) || { resume; abort "mktemp"; }
$RUN sh -c "cat > $T/$NEW" < "$PKG/$NEW"
$RUN sh -c "cat > $T/test.sh" < "$PKG/test.sh"
if ! $RUN sh "$T/test.sh" "$T/$NEW"; then $RUN rm -rf "$T"; resume; abort "tests of the new version failed"; fi

# ---------- 3. verified backup
B="$DATA/backup-$(date +%Y%m%d-%H%M%S)-change"
$RUN sh -c "umask 077 && mkdir '$B' && cp -p '$TARGET' '$B/' && cd '$B' && sha256sum \$(basename '$TARGET') > SHA256SUMS \
  && sha256sum -c --quiet SHA256SUMS" || { $RUN rm -rf "$T"; resume; abort "backup failed"; }

# ---------- 4. atomic swap: write next to target, set owner/mode, then mv
rollback() {
  echo "  rolling back from $B"
  if $RUN sh -c "cp -p '$B/$(basename "$TARGET")' '$TARGET.rb' && mv '$TARGET.rb' '$TARGET'" \
     && [ "$(sha "$TARGET")" = "$OLD_SHA" ]; then
    resume; echo "FAILED: $1 — rollback OK"; exit 3
  fi
  echo "FAILED: $1 — ROLLBACK FAILED, agent left PAUSED; backup at $B"; exit 4
}
$RUN sh -c "cp '$T/$NEW' '$TARGET.new' && chown root:root '$TARGET.new' && chmod 555 '$TARGET.new' \
  && mv '$TARGET.new' '$TARGET'" || rollback "swap"
$RUN rm -rf "$T"

# ---------- 5. post-validation (no AI calls)
[ "$(sha "$TARGET")" = "$NEW_SHA" ] || rollback "installed hash differs"
[ "$($RUN stat -c %a "$TARGET")" = 555 ] || rollback "unexpected file mode"
$RUN hermes config check >/dev/null 2>&1 || rollback "config check"
# [OMITTED] Production: run test suites against the INSTALLED file, `hermes hooks list/doctor`,
# compare fingerprints of untouched files, then an interactive operator approval of any new hook
# command (refusal => rollback).

# ---------- 6. resume and report
resume
echo "OK: $NEW installed and validated | backup $B"
exit 0
