#!/usr/bin/env python3
"""Minimal MCP stdio server: append-only analysis registry.

Origin: HERMES `trading_db` MCP server (coordinator only).
Sanitized example — not the production file. See README.md for what was adapted.

Tools:
  trading_registrar_analise    INSERT one analysis
  trading_registrar_resultado  INSERT one outcome for an existing analysis
  trading_consultar            SELECT up to 20 analyses
"""
import json
import math
import os
import re
import sys
import unicodedata

SERVER_NAME = "trading_db"
PROTOCOL = "2025-06-18"
SUPPORTED = ("2025-03-26", "2025-06-18")
HHMM = r"^([01][0-9]|2[0-3]):[0-5][0-9]$"
NUMBER = {"type": ["number", "null"]}


class Invalid(Exception):
    """Validation error: message is safe to return to the model."""


# --------------------------------------------------------------------------- database
def connect():
    # [ADAPTED] Production reads host/port/user/password from a root-owned file that agents
    # cannot read. Here a single DSN comes from the environment, e.g.
    #   TRADING_DB_DSN="host=localhost dbname=app user=app_writer sslmode=require"
    # The password should come from PGPASSFILE or a secret manager, never from the agent.
    import psycopg  # imported lazily so protocol tests run without the driver
    return psycopg.connect(
        os.environ["TRADING_DB_DSN"],
        connect_timeout=10,
        application_name="example-trading-db",
        prepare_threshold=None,  # safe behind transaction poolers (e.g. Supabase pooler)
    )


# --------------------------------------------------------------------------- validation
def text(v, name, max_len, required=False):
    if v is None or v == "":
        if required:
            raise Invalid(f"{name} is required")
        return None
    if not isinstance(v, str) or len(v) > max_len:
        raise Invalid(f"{name} is invalid")
    return v.strip() or None


def choice(v, name, allowed, required=False):
    """Accent- and case-insensitive enum match; returns the canonical value."""
    if v is None or v == "":
        if required:
            raise Invalid(f"{name} is required")
        return None
    if not isinstance(v, str):
        raise Invalid(f"{name} is invalid")
    norm = unicodedata.normalize("NFKD", v).encode("ascii", "ignore").decode().strip().lower()
    for canonical in allowed:
        if norm == canonical.lower():
            return canonical
    raise Invalid(f"{name} is invalid")


def number(v, name):
    if v is None:
        return None
    # bool is a subclass of int in Python: reject it explicitly
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or abs(v) > 1e9:
        raise Invalid(f"{name} must be a finite number")
    return v


# --------------------------------------------------------------------------- tools
def register_analysis(a):
    cutoff = text(a.get("horario_corte"), "horario_corte", 5)
    if cutoff and not re.fullmatch(HHMM, cutoff):
        raise Invalid("horario_corte is invalid")
    summary = a.get("resumo", {})
    if not isinstance(summary, dict):
        raise Invalid("resumo must be an object")
    summary_json = json.dumps(summary, ensure_ascii=False, allow_nan=False)
    if len(summary_json.encode()) > 15000:
        raise Invalid("resumo is too large")

    # [SIMPLIFIED] Production stores 17 columns (targets, validity, confidence, anonymised date...).
    row = {
        "ativo": choice(a.get("ativo"), "ativo", ["WIN", "WDO"], True),
        "timeframe": text(a.get("timeframe"), "timeframe", 10, True),
        "modo": choice(a.get("modo"), "modo", ["real", "simulador", "replay"], True),
        "horario_corte": cutoff,
        "vies": choice(a.get("vies"), "vies", ["alta", "baixa", "neutro"]),
        "entrada": number(a.get("entrada"), "entrada"),
        "stop": number(a.get("stop"), "stop"),
        "alvo1": number(a.get("alvo1"), "alvo1"),
        "risco_retorno": number(a.get("risco_retorno"), "risco_retorno"),
        "decisao_titan": choice(a.get("decisao_titan"), "decisao_titan",
                                ["VIAVEL PARA ESTUDO", "REJEITADA"], True),
    }
    if row["risco_retorno"] is not None and row["risco_retorno"] < 0:
        raise Invalid("risco_retorno cannot be negative")

    cols = list(row) + ["resumo"]
    # Column names come from the fixed dict above, never from input: no SQL injection surface.
    sql = "INSERT INTO hermes.trading_analises (%s) VALUES (%s) RETURNING id, criado_em" % (
        ", ".join(cols), ", ".join(["%s"] * len(cols)))
    with connect() as conn:
        conn.execute("SET LOCAL statement_timeout = '15s'")
        new_id, created = conn.execute(sql, list(row.values()) + [summary_json]).fetchone()
    return {"ok": True, "analise_id": new_id, "criado_em": created.isoformat()}


def register_outcome(a):
    aid = a.get("analise_id")
    if isinstance(aid, bool) or not isinstance(aid, int) or aid < 1:
        raise Invalid("analise_id is invalid")
    values = (
        aid,
        choice(a.get("desfecho"), "desfecho",
               ["alvo1", "alvo2", "stop", "expirou", "nao_acionada"], True),
        number(a.get("mfe_pontos"), "mfe_pontos"),
        number(a.get("mae_pontos"), "mae_pontos"),
    )
    with connect() as conn:
        conn.execute("SET LOCAL statement_timeout = '15s'")
        if not conn.execute("SELECT 1 FROM hermes.trading_analises WHERE id = %s", (aid,)).fetchone():
            raise Invalid("analysis does not exist")
        # An outcome is a NEW row; the original forecast is never edited.
        rid = conn.execute(
            "INSERT INTO hermes.trading_resultados (analise_id, desfecho, mfe_pontos, mae_pontos) "
            "VALUES (%s, %s, %s, %s) RETURNING id", values).fetchone()[0]
    return {"ok": True, "resultado_id": rid, "analise_id": aid}


def query(a):
    limit = a.get("limite", 10)
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 20:
        raise Invalid("limite must be 1..20")
    where, params = [], []
    if a.get("ativo"):
        where.append("ativo = %s")
        params.append(choice(a["ativo"], "ativo", ["WIN", "WDO"]))
    # [SIMPLIFIED] Production also filters by id, mode and date, and aggregates outcomes.
    sql = ("SELECT id, criado_em, ativo, timeframe, modo, vies, entrada, stop, alvo1, decisao_titan "
           "FROM hermes.trading_analises "
           + ("WHERE " + " AND ".join(where) + " " if where else "")
           + "ORDER BY id DESC LIMIT %s")
    params.append(limit)
    with connect() as conn:
        conn.read_only = True
        conn.execute("SET LOCAL statement_timeout = '15s'")
        cur = conn.execute(sql, params)
        names = [c.name for c in cur.description]
        rows = [dict(zip(names, r)) for r in cur.fetchall()]
        conn.rollback()
    return {"ok": True, "total": len(rows), "analises": rows}


TOOLS = {
    "trading_registrar_analise": (
        register_analysis,
        "Register a WIN/WDO study analysis. Never executes orders.",
        {"type": "object", "additionalProperties": False,
         "required": ["ativo", "timeframe", "modo", "decisao_titan"],
         "properties": {
             "ativo": {"type": "string", "enum": ["WIN", "WDO"]},
             "timeframe": {"type": "string", "maxLength": 10},
             "modo": {"type": "string", "enum": ["real", "simulador", "replay"]},
             "horario_corte": {"type": "string", "pattern": HHMM},
             "vies": {"type": "string", "enum": ["alta", "baixa", "neutro"]},
             "entrada": NUMBER, "stop": NUMBER, "alvo1": NUMBER, "risco_retorno": NUMBER,
             "decisao_titan": {"type": "string", "enum": ["VIAVEL PARA ESTUDO", "REJEITADA"]},
             "resumo": {"type": "object"}}}),
    "trading_registrar_resultado": (
        register_outcome,
        "Register the outcome reported by the user for an existing analysis.",
        {"type": "object", "additionalProperties": False, "required": ["analise_id", "desfecho"],
         "properties": {
             "analise_id": {"type": "integer", "minimum": 1},
             "desfecho": {"type": "string",
                          "enum": ["alvo1", "alvo2", "stop", "expirou", "nao_acionada"]},
             "mfe_pontos": NUMBER, "mae_pontos": NUMBER}}),
    "trading_consultar": (
        query,
        "List up to 20 recent analyses.",
        {"type": "object", "additionalProperties": False,
         "properties": {"ativo": {"type": "string", "enum": ["WIN", "WDO"]},
                        "limite": {"type": "integer", "minimum": 1, "maximum": 20}}}),
}


# --------------------------------------------------------------------------- protocol
def call_tool(name, args):
    try:
        if not isinstance(name, str) or name not in TOOLS:
            raise Invalid("unknown tool")
        if not isinstance(args, dict):
            raise Invalid("invalid arguments")
        if set(args) - set(TOOLS[name][2]["properties"]):
            raise Invalid("fields not allowed")  # enforce additionalProperties server-side
        out, is_error = TOOLS[name][0](args), False
    except Invalid as e:
        out, is_error = {"ok": False, "erro": str(e)}, True
    except Exception as e:  # never leak connection strings or stack traces to the model
        out, is_error = {"ok": False, "erro": f"failure ({type(e).__name__})"}, True
    return {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False, default=str)}],
            "isError": is_error}


def handle(msg):
    """Return the JSON-RPC response for one request, or None for notifications."""
    if not isinstance(msg, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid request"}}
    mid, method, params = msg.get("id"), msg.get("method"), msg.get("params") or {}
    if mid is None:
        return None  # notification (e.g. notifications/initialized): no response
    if not isinstance(params, dict):
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": "Invalid params"}}
    if method == "initialize":
        v = params.get("protocolVersion")
        result = {"protocolVersion": v if v in SUPPORTED else PROTOCOL,
                  "capabilities": {"tools": {"listChanged": False}},
                  "serverInfo": {"name": SERVER_NAME, "version": "1.0.0"}}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [{"name": n, "description": d, "inputSchema": s}
                            for n, (_, d, s) in TOOLS.items()]}
    elif method == "tools/call":
        result = call_tool(params.get("name"), params.get("arguments", {}))
    else:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "Method not found"}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def main():
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            resp = handle(json.loads(line))
        except ValueError:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        if resp is not None:
            print(json.dumps(resp, ensure_ascii=False, default=str), flush=True)


if __name__ == "__main__":
    main()
