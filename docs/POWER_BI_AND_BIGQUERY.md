# Next steps you do yourself: Power BI and BigQuery

Only add these tools to the project entry on your resume after you finish them.

## Power BI (Power BI Desktop is free from the Microsoft Store)

1. **Get data > Text/CSV**, then load from `powerbi_exports/`: `agg_category_month`, `category_growth_drivers`, `failure_reasons_recovery`, `merchant_segments`, `opportunity_sizing`.
2. Create these measures on `agg_category_month`:

```DAX
Approved Spend = SUM(agg_category_month[approved_spend])
Spend 2018 = CALCULATE([Approved Spend], agg_category_month[txn_year] = 2018)
Spend 2019 = CALCULATE([Approved Spend], agg_category_month[txn_year] = 2019)
Spend YoY % = DIVIDE([Spend 2019] - [Spend 2018], [Spend 2018])
Failure Rate = DIVIDE(SUM(agg_category_month[failed_transactions]), SUM(agg_category_month[transactions]))
Avg Ticket = DIVIDE([Approved Spend], SUM(agg_category_month[approved_purchases]))
```

3. Build three pages:
   - **Summary:** cards for Spend 2019, Spend YoY % and Failure Rate, a line chart by `month_start`, and a `category_group` slicer
   - **Failures:** unrecovered value by `reason`, and Failure Rate by `channel`
   - **Actions:** `opportunity_sizing` as a table sorted by `priority`
4. Check yourself: Spend 2019 should be 80,460,045.84 and Spend 2018 should be 80,548,152.38.

## BigQuery (the sandbox is free, no card needed)

1. Create a dataset named `mpa`.
2. Upload `data/processed/bigquery_fact_transactions.parquet` (38 MB, 2018 to Feb 2020) as table `fact_transactions`.
3. Upload `data/mcc_codes.csv` as table `dim_mcc` with schema auto-detect.
4. Paste in queries 01 to 09. They were written to avoid DuckDB-only syntax, but have **not been run on BigQuery**, so expect a possible small fix.
   Query 10 also needs the `load_audit` table, which exists only in the local database.
5. The results should match the CSVs in `powerbi_exports/`.
