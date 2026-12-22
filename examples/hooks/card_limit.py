#!/usr/bin/env python3
"""pre_tool_call hook for kanban_create / kanban_unblock. ANY FAILURE = BLOCK.

Origin: HERMES card-limit hook (v4). Sanitized example; see README.md for simplifications.

Usage (configured per profile):
  card_limit.py coordinator      # HERMES: apply limits
  card_limit.py deny             # specialists: never create cards
  card_limit.py test <db> <dir>  # local tests

Rules:
  - only the coordinator creates cards; workers (HERMES_KANBAN_TASK set) never do
  - kanban_unblock is always refused (a failure ends the analysis; no automatic retry)
  - at most MAX_OPEN live cards; at most MAX_WINDOW cards created in WINDOW_S seconds
  - the FIRST card of a user turn starts a batch only if nothing is live and the window
    still has room for a full analysis (3 cards): all three cards or none
"""
import fcntl
import json
import os
import sqlite3
import sys
import time

MAX_OPEN, MAX_WINDOW, WINDOW_S, RESERVATION_S, BATCH_S = 3, 9, 1200, 600, 300


def block(msg):
    print(json.dumps({"action": "block",
                      "message": msg + " Tell the user and stop; do not retry."}))
    sys.exit(2)


def sticky(conn, task_id):
    """[SIMPLIFIED] Mirror of the framework rule: a card whose latest blocked/unblocked event is
    'blocked' is never auto-promoted, so it is inert. (Production also checks sticky gave_up.)"""
    row = conn.execute("select kind from task_events where task_id = ? and kind in ('blocked','unblocked') "
                       "order by id desc limit 1", (task_id,)).fetchone()
    return bool(row) and row[0] == "blocked"


def live_cards(conn):
    open_ids = [r[0] for r in conn.execute("select id from tasks where status not in ('done','archived')")]
    inert = {tid for (tid, fails, max_r) in conn.execute(
                 "select id, consecutive_failures, max_retries from tasks where status = 'blocked'")
             if (max_r is not None and int(fails or 0) >= int(max_r)) or sticky(conn, tid)}
    queue = list(inert)
    while queue:  # 'todo' cards depending on an inert card will never be promoted either
        for (child,) in conn.execute("select l.child_id from task_links l join tasks t on t.id = l.child_id "
                                     "where l.parent_id = ? and t.status = 'todo'", (queue.pop(),)):
            if child not in inert:
                inert.add(child)
                queue.append(child)
    return len([t for t in open_ids if t not in inert])


def load_json(path, default):
    try:
        with open(path) as fh:
            return json.load(fh)
    except FileNotFoundError:
        return default


def save_json(path, value):
    with open(path + ".tmp", "w") as fh:
        json.dump(value, fh)
    os.replace(path + ".tmp", path)  # atomic


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "deny":
        block("Only the HERMES coordinator can create cards.")
    if mode == "coordinator":
        home = os.environ.get("HERMES_HOME", "/data")          # [ADAPTED] placeholder
        db, state = os.path.join(home, "kanban.db"), os.path.join(home, "card-limit-state")
    elif mode == "test" and len(sys.argv) == 4:
        db, state = sys.argv[2], sys.argv[3]
    else:
        block("Hook misconfigured (invalid mode).")

    payload = json.loads(sys.stdin.read() or "{}")
    tool = (payload.get("tool_name") or "").split("__")[-1]
    if tool == "kanban_unblock":
        block("Unblocking cards is not allowed: a failure ends the analysis without retry.")
    if tool not in ("", "kanban_create"):
        sys.exit(0)
    if os.environ.get("HERMES_KANBAN_TASK"):
        block("Workers cannot create cards.")
    if not os.path.isfile(db) or not os.path.isdir(state):
        block("Board or hook state unavailable.")

    extra = payload.get("extra") if isinstance(payload.get("extra"), dict) else {}
    batch_key = str(extra.get("turn_id") or payload.get("session_id") or "").strip()

    with open(os.path.join(state, "lock"), "a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)  # serialise parallel kanban_create calls
        now = time.time()
        res_path, batch_path = os.path.join(state, "reservations.json"), os.path.join(state, "batch.json")
        reservations, batch = load_json(res_path, []), load_json(batch_path, {})

        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=5)
        try:
            live = live_cards(conn)
            window = conn.execute("select count(*) from tasks where created_at >= ?",
                                  (now - WINDOW_S,)).fetchone()[0]
            max_rowid = conn.execute("select coalesce(max(rowid), 0) from tasks").fetchone()[0]
            base = min([r["rowid"] for r in reservations], default=max_rowid)
            new_rows = [x for (x,) in conn.execute("select rowid from tasks where rowid > ? order by rowid", (base,))]
        finally:
            conn.close()

        # A reservation is confirmed by the first card created after it; unconfirmed ones expire.
        pending = []
        for r in sorted(reservations, key=lambda r: r["ts"]):
            match = next((x for x in new_rows if x > r["rowid"]), None)
            if match is not None:
                new_rows.remove(match)
            elif now - r["ts"] < RESERVATION_S:
                pending.append(r)

        same_batch = (bool(batch_key) and batch.get("key") == batch_key
                      and now - float(batch.get("ts", 0)) < BATCH_S and int(batch.get("n", 0)) < MAX_OPEN)
        if not same_batch:
            if live + len(pending) > 0:
                block(f"A previous analysis is still running ({live} open, {len(pending)} being created); "
                      "no card of this new analysis was created.")
            if window + len(pending) + MAX_OPEN > MAX_WINDOW:
                block(f"Global limit of {MAX_WINDOW} cards per {WINDOW_S // 60} min: not enough room "
                      "for a full analysis; no card was created.")
            batch = {"key": batch_key, "ts": now, "n": 0}
        if live + len(pending) >= MAX_OPEN:
            block(f"Limit of {MAX_OPEN} open cards reached.")
        if window + len(pending) >= MAX_WINDOW:
            block(f"Global limit of {MAX_WINDOW} cards per {WINDOW_S // 60} min reached.")

        pending.append({"ts": now, "rowid": max_rowid})
        batch["n"] = int(batch.get("n", 0)) + 1
        save_json(res_path, pending)
        save_json(batch_path, batch)
    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except BaseException as e:  # fail closed
        block(f"Hook failure ({type(e).__name__}); card creation blocked for safety.")
