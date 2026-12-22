#!/usr/bin/env python3
"""pre_tool_call scope guard for specialist agents (ATLAS, ORION, TITAN). ANY FAILURE = BLOCK.

Origin: HERMES scope hook. Sanitized example.

  kanban_show / kanban_comment  -> only the agent's own card (and, for show, its parents)
  kanban_list / attachments     -> blocked
  read_file                     -> only inside the skills directory
  search_files                  -> blocked

Why: workers were observed opening cards of PAST analyses ("recent work" hints in their context),
which wastes turns and risks contaminating a replay study with later information.
"""
import json
import os
import sqlite3
import sys

HOME = os.environ.get("HERMES_HOME", "/data")                       # [ADAPTED] placeholder
DB = os.path.join(HOME, "kanban.db")
SKILLS = os.path.realpath(os.path.join(HOME, "skills-trading", "orion"))
BLOCKED = {"kanban_list", "kanban_attachments", "kanban_attach", "kanban_attach_url"}
CONTINUE = "Everything you need is in your first message (card and parent results). Finish the task."


def block(msg):
    print(json.dumps({"action": "block", "message": msg + " " + CONTINUE}))
    sys.exit(2)


def main():
    payload = json.loads(sys.stdin.read() or "{}")
    tool = (payload.get("tool_name") or "").split("__")[-1]
    args = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}

    if tool == "search_files":
        block("File search is outside the specialists' flow.")
    if tool == "read_file":
        path = args.get("path")
        # realpath defeats '../' and symlink tricks
        if isinstance(path, str) and os.path.isabs(path) and \
                os.path.realpath(path).startswith(SKILLS + os.sep):
            sys.exit(0)
        block("Read outside scope: only skill files are allowed.")
    if tool in BLOCKED:
        block(f"{tool} is not part of the specialists' flow.")
    if tool not in ("kanban_show", "kanban_comment"):
        sys.exit(0)

    # [SIMPLIFIED] Production falls back to matching the session with the run-admission event and
    # then to the single running card of the profile when the env var is absent.
    own = os.environ.get("HERMES_KANBAN_TASK", "").strip()
    if not own:
        block("Scope undefined (own card not identified).")
    target = args.get("task_id")
    if target in (None, "", own):
        sys.exit(0)
    if not isinstance(target, str) or len(target) > 64:
        block("Out of scope.")

    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=5)
    try:
        parents = {r[0] for r in conn.execute("select parent_id from task_links where child_id = ?", (own,))}
    finally:
        conn.close()
    if tool == "kanban_show" and target in parents:
        sys.exit(0)
    block("Out of scope: only your card and its parents.")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except BaseException as e:
        block(f"Scope hook failure ({type(e).__name__}); action blocked for safety.")
