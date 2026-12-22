#!/usr/bin/env python3
"""on_kanban_worker_exited observer: make provider credit/quota failures visible. NEVER RAISES.

Origin: HERMES credit-alert hook (K4/P3). Sanitized example.

Problem: a worker that gets HTTP 402 (credit) or 429 (quota) exits as `rate_limited`. The framework
re-queues the card without counting a failure, a long cooldown parks it, and the coordinator is
NOT woken (rate_limited is not a wake event). The analysis stops silently.

This hook, only for rate_limited exits of specialist cards:
  1. blocks the card through the official CLI with a human-readable reason; the gateway's
     notifier then posts "<card> blocked: <reason>" to Telegram — no AI call, works with zero balance;
  2. cancels (blocks) siblings of the same analysis that have NOT started: their common child (TITAN)
     can never run, so running them would only spend money.
It never creates runs, never unblocks, never re-queues.
"""
import json
import os
import re
import sqlite3
import subprocess
import sys

HOME = os.environ.get("HERMES_HOME", "/data")                 # [ADAPTED] placeholder
DB = os.path.join(HOME, "kanban.db")
LOGS = os.path.join(HOME, "kanban", "logs")
HERMES = os.environ.get("HERMES_BIN", "hermes")
AGENTS = {"pesquisa": "ATLAS", "engenharia": "ORION", "automacoes": "TITAN"}
CREDIT = re.compile(r"\b402\b|exceed your available credits|can only afford|insufficient[_ ]credits", re.I)


def log(msg):
    print("credit-alert: " + msg, file=sys.stderr)


def reason(task_id):
    """Read only the last 64 KB of this card's worker log to tell credit (402) from quota (429)."""
    try:
        with open(os.path.join(LOGS, task_id + ".log"), "rb") as fh:
            fh.seek(0, 2)
            fh.seek(max(0, fh.tell() - 65536))
            tail = fh.read().decode("utf-8", "replace")
    except OSError:
        tail = ""
    return "insufficient OpenRouter credit (HTTP 402)" if CREDIT.search(tail) else "AI provider quota limit"


def cli_block(task_id, text):
    env = dict(os.environ)
    env.pop("HERMES_KANBAN_TASK", None)
    return subprocess.run([HERMES, "kanban", "block", task_id, text, "--kind", "needs_input"],
                          env=env, capture_output=True, text=True, timeout=30)


def main():
    event = json.loads(sys.stdin.read() or "{}")
    if event.get("hook_event_name") not in (None, "on_kanban_worker_exited"):
        return
    extra = event.get("extra") if isinstance(event.get("extra"), dict) else {}
    if extra.get("outcome") != "rate_limited":
        return
    task_id = str(extra.get("task_id") or "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{4,64}", task_id):
        return log("invalid task_id")

    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=10)
    try:
        row = conn.execute("select status, assignee from tasks where id = ?", (task_id,)).fetchone()
        last = conn.execute("select outcome from task_runs where task_id = ? order by id desc limit 1",
                            (task_id,)).fetchone()
    finally:
        conn.close()
    # Act only on the exact state we expect: a parked specialist card whose last run was rate_limited.
    if not row or row[0] != "ready" or row[1] not in AGENTS or not last or last[0] != "rate_limited":
        return log(f"{task_id} ignored")

    why = reason(task_id)
    r = cli_block(task_id, f"{AGENTS[row[1]]}: {why}. Analysis interrupted, no automatic retry; "
                           "send a new /analise after fixing it.")
    if r.returncode != 0:
        return log(f"block failed rc={r.returncode}")

    # [OMITTED] Production first switches this card's subscription to notify-only (so the notice is
    # a fixed gateway message and does not wake the coordinator) and removes siblings' subscriptions.

    # Siblings = other parents of the same child (TITAN) that are ready and have never started.
    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=10)
    try:
        siblings = [(i, a) for (i, a) in conn.execute(
            "select distinct t.id, t.assignee from task_links l1 "
            "join task_links l2 on l2.child_id = l1.child_id join tasks t on t.id = l2.parent_id "
            "where l1.parent_id = ? and t.id <> ? and t.status = 'ready' and t.current_run_id is null",
            (task_id, task_id)) if a in AGENTS]
    finally:
        conn.close()
    for sib, agent in siblings:
        cli_block(sib, f"{AGENTS[agent]}: cancelled before running; {AGENTS[row[1]]} failed ({why}).")


if __name__ == "__main__":
    try:
        main()
    except BaseException as e:  # observer: never break the dispatcher
        log(f"failure {type(e).__name__}; nothing else changed")
    sys.exit(0)
