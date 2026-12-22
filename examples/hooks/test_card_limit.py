"""Tests for card_limit.py against a temporary SQLite board. No network, no AI.

[SIMPLIFIED] Production runs 53 tests (concurrency, corrupted state, sticky rules, expiry...).
The board schema below is a minimal subset of the real Hermes kanban.db.
"""
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "card_limit.py")


class CardLimitTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "kanban.db")
        self.state = os.path.join(self.tmp.name, "state")
        os.mkdir(self.state)
        c = sqlite3.connect(self.db)
        c.executescript("""
            create table tasks (id text primary key, status text, assignee text,
                                consecutive_failures int default 0, max_retries int, created_at real);
            create table task_events (id integer primary key, task_id text, kind text, payload text);
            create table task_links (parent_id text, child_id text);
        """)
        c.commit()
        c.close()

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, tid, status, created=None, fails=0, max_retries=1):
        c = sqlite3.connect(self.db)
        c.execute("insert into tasks values (?,?,?,?,?,?)",
                  (tid, status, "pesquisa", fails, max_retries, created or time.time()))
        c.commit()
        c.close()

    def run_hook(self, tool="kanban_create", mode="test", turn="turn-1", env_extra=None):
        env = {k: v for k, v in os.environ.items() if k != "HERMES_KANBAN_TASK"}
        env.update(env_extra or {})
        args = [sys.executable, HOOK, mode] + ([self.db, self.state] if mode == "test" else [])
        p = subprocess.run(args, input=json.dumps({"tool_name": tool, "extra": {"turn_id": turn}}),
                           capture_output=True, text=True, env=env)
        return p.returncode

    def test_three_cards_of_one_batch_allowed_fourth_blocked(self):
        for i in range(3):
            self.assertEqual(self.run_hook(), 0)
            self.add(f"t{i}", "ready")
        self.assertEqual(self.run_hook(), 2)

    def test_new_analysis_blocked_while_previous_is_live(self):
        self.add("old", "running")
        self.assertEqual(self.run_hook(turn="turn-2"), 2)

    def test_inert_blocked_card_does_not_count(self):
        self.add("dead", "blocked", fails=1, max_retries=1)
        self.assertEqual(self.run_hook(turn="turn-3"), 0)

    def test_window_without_room_for_full_analysis(self):
        for i in range(7):
            self.add(f"d{i}", "done")
        self.assertEqual(self.run_hook(turn="turn-4"), 2)  # 7 + 3 > 9: no card at all

    def test_unblock_always_refused(self):
        self.assertEqual(self.run_hook(tool="kanban_unblock"), 2)

    def test_workers_and_deny_mode_blocked(self):
        self.assertEqual(self.run_hook(env_extra={"HERMES_KANBAN_TASK": "t_x"}), 2)
        self.assertEqual(self.run_hook(mode="deny"), 2)

    def test_fail_closed_on_missing_board(self):
        os.remove(self.db)
        self.assertEqual(self.run_hook(), 2)


if __name__ == "__main__":
    unittest.main()
