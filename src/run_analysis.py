"""Run every query in sql/, save results as tables (for the app) and CSVs (for Power BI / Excel).

Usage: python src/run_analysis.py [--db PATH] [--out DIR] [--reports PATH]
"""
import argparse
import time
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]

# Small aggregate that the dashboard filters and the AI assistant query
AGG = """
SELECT f.month_start, f.txn_year, d.category_group, d.category, f.channel,
       COUNT(*) AS transactions,
       SUM(CASE WHEN NOT f.is_failed AND NOT f.is_refund THEN 1 ELSE 0 END)        AS approved_purchases,
       SUM(CASE WHEN NOT f.is_failed AND NOT f.is_refund THEN f.amount ELSE 0 END) AS approved_spend,
       SUM(CASE WHEN f.is_failed THEN 1 ELSE 0 END)                                AS failed_transactions,
       SUM(CASE WHEN f.is_failed AND NOT f.is_refund THEN f.amount ELSE 0 END)     AS failed_value,
       SUM(CASE WHEN NOT f.is_failed AND f.is_refund THEN -f.amount ELSE 0 END)    AS refund_value
FROM mpa.fact_transactions AS f JOIN mpa.dim_mcc AS d ON f.mcc = d.mcc
WHERE f.txn_year IN (2018, 2019)
GROUP BY ALL ORDER BY ALL
"""


def run(db: Path, out: Path, reports: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    reports.parent.mkdir(parents=True, exist_ok=True)
    reports.unlink(missing_ok=True)
    con = duckdb.connect()
    con.execute(f"ATTACH '{db.as_posix()}' AS warehouse (READ_ONLY)")
    con.execute("USE warehouse")
    con.execute(f"ATTACH '{reports.as_posix()}' AS rpt")
    queries = {f.stem[3:]: f.read_text(encoding="utf-8") for f in sorted((ROOT / "sql").glob("[0-9]*.sql"))}
    queries["agg_category_month"] = AGG
    for name, sql in queries.items():
        t = time.time()
        con.execute(f"CREATE TABLE rpt.{name} AS {sql}")
        n = con.execute(f"SELECT COUNT(*) FROM rpt.{name}").fetchone()[0]
        con.execute(f"COPY rpt.{name} TO '{(out / (name + '.csv')).as_posix()}' (HEADER)")
        print(f"{name:32} {n:>7,} rows  {time.time() - t:5.1f}s")
    failed = con.execute("SELECT check_name, issues FROM rpt.data_quality WHERE issues <> 0").fetchall()
    con.close()
    if failed:
        raise SystemExit(f"DATA QUALITY FAILED: {failed}")
    print("All data quality checks passed")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--db", type=Path, default=ROOT / "data/processed/warehouse.duckdb")
    p.add_argument("--out", type=Path, default=ROOT / "powerbi_exports")
    p.add_argument("--reports", type=Path, default=ROOT / "data/reports.duckdb")
    a = p.parse_args()
    run(a.db, a.out, a.reports)
