"""Plain-English question -> SQL -> answer, with guardrails.

The model only ever writes SQL. Numbers shown to the user come from the database, never from the model.
Works with any OpenAI-compatible endpoint (NVIDIA NIM by default). Set in the environment:
  LLM_API_KEY   (required)
  LLM_BASE_URL  (default https://integrate.api.nvidia.com/v1)
  LLM_MODEL     (required, a chat model your key can use)
"""
import json
import os
import re
import threading
import urllib.request
from pathlib import Path

import duckdb
import pandas as pd

REPORTS = Path(__file__).resolve().parents[1] / "data/reports.duckdb"
MAX_ROWS = 200
TIMEOUT_S = 10

RULES = """You write one DuckDB SELECT query that answers a business question about card payments.
Rules:
- Use only the tables and columns listed. Return SQL only, with no explanation.
- For rates, SUM the counts first and then divide. Never average pre-computed percentages.
- failure rate = SUM(failed_transactions) / SUM(transactions). spend means approved_spend.
- Data covers 2018 and 2019 only. If the question cannot be answered from these tables, return exactly: CANNOT_ANSWER
"""


class UnsafeQuery(ValueError):
    pass


def connect(path: Path = REPORTS) -> duckdb.DuckDBPyConnection:
    """Read-only, no file or network access, and settings that a query cannot turn back on."""
    con = duckdb.connect(str(path), read_only=True)
    con.execute("SET enable_external_access = false")
    con.execute("SET lock_configuration = true")
    return con


def schema_text(con) -> str:
    rows = con.execute("""SELECT table_name, string_agg(column_name || ' ' || data_type, ', ' ORDER BY ordinal_position)
                          FROM information_schema.columns GROUP BY 1 ORDER BY 1""").fetchall()
    return "\n".join(f"{t}({c})" for t, c in rows)


def clean(text: str) -> str:
    m = re.search(r"```(?:sql)?\s*(.*?)```", text, re.S | re.I)
    return (m.group(1) if m else text).strip().rstrip(";").strip()


def run_safe(con, sql: str) -> pd.DataFrame:
    """Run a single SELECT with a row cap and a timeout; reject anything else."""
    try:
        statements = duckdb.extract_statements(sql)
    except duckdb.Error as e:
        raise UnsafeQuery(f"Not valid SQL: {e}") from e
    if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
        raise UnsafeQuery("Only a single SELECT query is allowed.")
    timer = threading.Timer(TIMEOUT_S, con.interrupt)
    timer.start()
    try:
        return con.execute(f"SELECT * FROM (\n{clean(sql)}\n) LIMIT {MAX_ROWS}").df()
    finally:
        timer.cancel()


def ask_model(question: str, schema: str) -> str:
    base = os.environ.get("LLM_BASE_URL", "https://integrate.api.nvidia.com/v1").rstrip("/")
    body = {"model": os.environ["LLM_MODEL"], "temperature": 0, "max_tokens": 600,
            "messages": [{"role": "system", "content": f"{RULES}\nTables:\n{schema}"},
                         {"role": "user", "content": question}]}
    req = urllib.request.Request(f"{base}/chat/completions", json.dumps(body).encode(),
                                 {"Authorization": f"Bearer {os.environ['LLM_API_KEY']}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return clean(json.load(r)["choices"][0]["message"]["content"])


def configured() -> bool:
    return bool(os.environ.get("LLM_API_KEY") and os.environ.get("LLM_MODEL"))


def answer(con, question: str) -> tuple[str, pd.DataFrame | None]:
    sql = ask_model(question, schema_text(con))
    if sql.upper().startswith("CANNOT_ANSWER"):
        return sql, None
    return sql, run_safe(con, sql)
