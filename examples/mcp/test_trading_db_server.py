"""Protocol and validation tests for trading_db_server.py.

No database and no network: the connection function is replaced by a fake.
[ADAPTED] Production has an equivalent offline suite run inside the container before installation.
"""
import json
import unittest
from unittest import mock

import trading_db_server as srv


class FakeConn:
    """Records SQL and returns canned rows; mimics psycopg's context manager."""

    def __init__(self, rows):
        self.rows, self.sql = list(rows), []
        self.read_only = False

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=None):
        self.sql.append(sql)
        return self

    def fetchone(self):
        return self.rows.pop(0) if self.rows else None

    def rollback(self):
        pass


def payload(resp):
    return json.loads(resp["result"]["content"][0]["text"])


class ProtocolTests(unittest.TestCase):
    def test_initialize_negotiates_version(self):
        r = srv.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                        "params": {"protocolVersion": "1999-01-01"}})
        self.assertEqual(r["result"]["protocolVersion"], srv.PROTOCOL)

    def test_tools_list_exposes_three_fixed_tools(self):
        r = srv.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = sorted(t["name"] for t in r["result"]["tools"])
        self.assertEqual(names, sorted(srv.TOOLS))
        for t in r["result"]["tools"]:
            self.assertFalse(t["inputSchema"]["additionalProperties"])

    def test_notification_gets_no_response(self):
        self.assertIsNone(srv.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}))

    def test_unknown_method(self):
        r = srv.handle({"jsonrpc": "2.0", "id": 3, "method": "resources/list"})
        self.assertEqual(r["error"]["code"], -32601)


class ValidationTests(unittest.TestCase):
    def call(self, name, args):
        return payload(srv.handle({"jsonrpc": "2.0", "id": 9, "method": "tools/call",
                                   "params": {"name": name, "arguments": args}}))

    def test_rejects_asset_out_of_scope(self):
        out = self.call("trading_registrar_analise",
                        {"ativo": "PETR4", "timeframe": "5min", "modo": "real",
                         "decisao_titan": "REJEITADA"})
        self.assertFalse(out["ok"])

    def test_rejects_extra_fields(self):
        out = self.call("trading_consultar", {"sql": "DROP TABLE x"})
        self.assertEqual(out["erro"], "fields not allowed")

    def test_rejects_bool_as_number(self):
        out = self.call("trading_registrar_resultado", {"analise_id": True, "desfecho": "stop"})
        self.assertFalse(out["ok"])

    def test_limit_bounds(self):
        self.assertFalse(self.call("trading_consultar", {"limite": 500})["ok"])

    def test_accent_insensitive_enum_and_insert(self):
        fake = FakeConn([(42, mock.Mock(isoformat=lambda: "2026-01-01T00:00:00"))])
        with mock.patch.object(srv, "connect", return_value=fake):
            out = self.call("trading_registrar_analise",
                            {"ativo": "win", "timeframe": "5min", "modo": "Replay",
                             "horario_corte": "10:35", "decisao_titan": "viável para estudo"})
        self.assertTrue(out["ok"])
        self.assertEqual(out["analise_id"], 42)
        self.assertTrue(any(s.startswith("INSERT INTO hermes.trading_analises") for s in fake.sql))

    def test_outcome_requires_existing_analysis(self):
        with mock.patch.object(srv, "connect", return_value=FakeConn([None])):
            out = self.call("trading_registrar_resultado", {"analise_id": 7, "desfecho": "alvo1"})
        self.assertEqual(out["erro"], "analysis does not exist")

    def test_unexpected_errors_do_not_leak_details(self):
        with mock.patch.object(srv, "connect", side_effect=RuntimeError("password=secret")):
            out = self.call("trading_registrar_resultado", {"analise_id": 7, "desfecho": "stop"})
        self.assertEqual(out["erro"], "failure (RuntimeError)")


if __name__ == "__main__":
    unittest.main()
