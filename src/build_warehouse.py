"""Raw CSV -> star schema (DuckDB), with row reconciliation.

Usage: python src/build_warehouse.py [--csv PATH] [--db PATH]
"""
import argparse
import time
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data/raw/tabformer/card_transaction.v1.csv"
DB = ROOT / "data/processed/warehouse.duckdb"


def build(csv: Path, db: Path) -> None:
    db.parent.mkdir(parents=True, exist_ok=True)
    db.unlink(missing_ok=True)
    con = duckdb.connect(str(db))
    con.execute("CREATE SCHEMA mpa")

    # Staging: everything as text, so a bad value fails loudly in the cast below
    con.execute("""
        CREATE TEMP TABLE stg AS
        SELECT * FROM read_csv(?, header = true, all_varchar = true)
    """, [str(csv)])
    raw_rows = con.execute("SELECT COUNT(*) FROM stg").fetchone()[0]

    con.execute("""
        CREATE TABLE mpa.dim_mcc AS
        SELECT mcc::INTEGER AS mcc, category, category_group
        FROM read_csv(?, header = true, all_varchar = true)
    """, [str(ROOT / "data/mcc_codes.csv")])

    # DISTINCT removes rows identical in all 15 source columns
    con.execute("""
        CREATE TABLE mpa.fact_transactions AS
        SELECT *, epoch(txn_ts)::BIGINT // 60 AS txn_minute FROM (SELECT
            "User" || '-' || "Card"                              AS card_id,
            make_timestamp("Year"::INT, "Month"::INT, "Day"::INT,
                split_part("Time", ':', 1)::INT, split_part("Time", ':', 2)::INT, 0) AS txn_ts,
            make_date("Year"::INT, "Month"::INT, 1)              AS month_start,
            "Year"::INTEGER                                      AS txn_year,
            "Merchant Name"                                      AS merchant_id,
            "MCC"::INTEGER                                       AS mcc,
            replace("Use Chip", ' Transaction', '')              AS channel,
            "Merchant State"                                     AS merchant_state,
            replace("Amount", '$', '')::DOUBLE                   AS amount,
            replace("Amount", '$', '')::DOUBLE < 0                AS is_refund,  -- not LIKE '-': the source has '$-0.00' rows
            "Errors?" IS NOT NULL                                AS is_failed,
            rtrim("Errors?", ',')                                AS failure_reason,
            "Is Fraud?" = 'Yes'                                  AS is_fraud
        FROM (SELECT DISTINCT * FROM stg))
        ORDER BY txn_ts
    """)
    loaded = con.execute("SELECT COUNT(*) FROM mpa.fact_transactions").fetchone()[0]
    dupes = raw_rows - loaded
    con.execute("CREATE TABLE mpa.load_audit AS SELECT ?::BIGINT raw_rows, ?::BIGINT duplicate_rows_removed, ?::BIGINT loaded_rows",
                [raw_rows, dupes, loaded])
    print(f"raw {raw_rows:,} | exact duplicates removed {dupes:,} | loaded {loaded:,}")
    con.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--csv", type=Path, default=CSV)
    p.add_argument("--db", type=Path, default=DB)
    a = p.parse_args()
    t = time.time()
    build(a.csv, a.db)
    print(f"done in {time.time() - t:.0f}s")
