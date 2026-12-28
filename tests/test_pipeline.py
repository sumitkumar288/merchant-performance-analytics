"""Runs the whole pipeline on a tiny hand-made file where every answer is known."""
import sys
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import assistant  # noqa: E402
from build_warehouse import build  # noqa: E402
from run_analysis import run  # noqa: E402

HEADER = "User,Card,Year,Month,Day,Time,Amount,Use Chip,Merchant Name,Merchant City,Merchant State,Zip,MCC,Errors?,Is Fraud?"


def row(card, date, time, amount, merchant="M1", mcc=5812, channel="Chip", error=""):
    y, m, d = date.split("-")
    err = f'"{error},"' if error else ""
    return f"{card},0,{y},{int(m)},{int(d)},{time},${amount:.2f},{channel} Transaction,{merchant},City,CA,90001.0,{mcc},{err},No"


ROWS = [
    row(1, "2018-01-05", "10:00", 100),
    row(1, "2018-01-05", "10:00", 100),                                     # exact duplicate: removed
    row(1, "2019-01-05", "10:00", 150),
    row(1, "2019-01-06", "10:00", -30),                                     # refund
    row(1, "2019-01-07", "10:00", 0).replace("$0.00", "$-0.00"),            # not a refund
    row(2, "2019-02-01", "09:00", 40, error="Technical Glitch"),            # recovered after 30 minutes
    row(2, "2019-02-01", "09:30", 40),
    row(3, "2019-03-01", "09:00", 80, error="Technical Glitch"),            # success is 24h01m later: not recovered
    row(3, "2019-03-02", "09:01", 80),
    row(4, "2019-12-31", "23:50", 25, error="Bad PIN"),                     # recovered across the year end
    row(4, "2020-01-01", "00:10", 25),
    row(5, "2019-04-01", "12:00", 60, channel="Online", error="Bad CVV"),   # never recovered
]


@pytest.fixture(scope="session")
def reports(tmp_path_factory):
    d = tmp_path_factory.mktemp("p")
    (d / "t.csv").write_text("\n".join([HEADER, *ROWS]) + "\n")
    build(d / "t.csv", d / "w.duckdb")
    run(d / "w.duckdb", d / "out", d / "r.duckdb")   # raises if a data quality check fails
    return d / "r.duckdb"


@pytest.fixture()
def con(reports):
    c = assistant.connect(reports)
    yield c
    c.close()


def test_spend_excludes_failures_refunds_and_duplicates(con):
    got = dict(con.execute("SELECT txn_year, SUM(approved_spend) FROM agg_category_month GROUP BY 1").fetchall())
    assert got == {2018: 100, 2019: 150 + 40 + 80}


def test_growth_drivers_add_up(con):
    change, vol, ticket = con.execute("SELECT spend_change, volume_effect, ticket_effect FROM category_growth_drivers").fetchone()
    assert change == 170 and vol + ticket == pytest.approx(change)


def test_24h_recovery(con):
    got = {(c, r): (n, u) for c, r, n, u in con.execute(
        "SELECT channel, reason, failures, unrecovered_value FROM failure_reasons_recovery").fetchall()}
    assert got[("Chip", "Technical glitch")] == (2, 80)
    assert got[("Chip", "Bad PIN")] == (1, 0)
    assert got[("Online", "Card details entry error")] == (1, 60)


def test_opportunity_only_counts_fixable_unrecovered(con):
    assert con.execute("SELECT SUM(unrecovered_value) FROM opportunity_sizing").fetchone()[0] == 80 + 60


@pytest.mark.parametrize("sql", [
    "DROP TABLE monthly_kpis",
    "SELECT 1; DROP TABLE monthly_kpis",
    "UPDATE monthly_kpis SET refunds = 0",
    "COPY monthly_kpis TO 'x.csv'",
    "SET enable_external_access = true",
    "ATTACH 'other.duckdb'",
    "this is not sql",
])
def test_guardrails_reject(con, sql):
    with pytest.raises(assistant.UnsafeQuery):
        assistant.run_safe(con, sql)


def test_guardrails_block_file_reads(con):
    with pytest.raises(duckdb.Error):
        assistant.run_safe(con, "SELECT * FROM read_csv('C:/Windows/win.ini')")


def test_row_cap(con):
    assert len(assistant.run_safe(con, "SELECT * FROM range(100000)")) == assistant.MAX_ROWS


def test_eval_answers_are_valid_sql(con):
    import json
    for case in json.loads((ROOT / "tests/eval_questions.json").read_text(encoding="utf-8")):
        if case["sql"]:
            assistant.run_safe(con, case["sql"])
