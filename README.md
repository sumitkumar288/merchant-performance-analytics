# Merchant Performance Analytics

Which merchants and categories are growing or declining, where do card payments fail, and which failures are worth fixing first?

An end-to-end analysis of **24.4 million synthetic card transactions**: Python loading, a SQL star schema, ten business queries, data quality checks, a Streamlit dashboard and a guarded question-answering assistant.

> **The data is synthetic** (IBM TabFormer). The findings demonstrate the method. They are not facts about real customers, merchants or any card network.

![Payment failures](docs/failures.png)

## Findings (2019 vs 2018)

1. **Flat total spend hides a travel decline.** Approved spend was $80.46M, down 0.11%. Branded airlines fell $215K (-9.1%), and 94% of that came from fewer purchases, not cheaper tickets.
2. **"Failed" does not mean "lost".** $1.73M of purchases failed, but in 36.9% of failures the customer bought successfully at the same merchant within 24 hours. That leaves $1.09M unrecovered.
3. **Online fails about 1.5 times as often as chip** (2.29% vs 1.49%). Card-detail entry errors cause 56% of online failures.
4. **Spend is concentrated.** The top 10% of merchants bring in 88% of spend, and they also have the highest failure rate (1.67% vs 1.08% for the bottom 60%).

## Recommendations

1. **Start with online card-entry errors** in tolls, telecom, utilities and streaming TV. Inline card validation and saved credentials target the cause directly.
2. **Monitor technical glitches for high-value merchants.** Glitches left $114K unrecovered.
3. **Investigate the airline volume drop** before offering price incentives, because ticket size barely moved.

Fixable failures left $205K unrecovered. Winning back 25% would be worth about **$51K a year** in this dataset. The 25% is an assumption, not a measured result.

## The queries

| File | Question | SQL used |
|---|---|---|
| `01_monthly_kpis` | How are spend and failures trending? | CTE, `LAG` |
| `02_category_growth_drivers` | Is growth from volume or ticket size? | `JOIN`, decomposition |
| `03_top_merchants_by_category` | Who leads each category? | `RANK`, `QUALIFY` |
| `04_failure_rate_by_category` | Where do payments fail most? | `HAVING`, index vs average |
| `05_failure_reasons_recovery` | Why do they fail, and do customers return? | Forward window frame |
| `06_merchant_segments` | How concentrated is spend? | `NTILE` |
| `07_declining_merchants` | Which established merchants are shrinking? | Chained CTEs |
| `08_opportunity_sizing` | What is worth fixing first? | Scenario model |
| `09_failure_anomalies` | Any unusual months? | Z-scores (none found) |
| `10_data_quality` | Can the data be trusted? | Reconciliation, anti-join |

## Run it

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app/dashboard.py        # uses the included data/reports.duckdb
pytest                                # tests on a small file with known answers
```

To rebuild from the raw data, download `transactions.tgz` from [IBM TabFormer](https://github.com/IBM/TabFormer), extract it to `data/raw/tabformer/`, then run:

```bash
python src/build_warehouse.py
python src/run_analysis.py
```

### Turn on the assistant (optional)

Set `LLM_API_KEY` and `LLM_MODEL` for any OpenAI-compatible service (NVIDIA by default; change it with `LLM_BASE_URL`), then start the app. `python src/evaluate_assistant.py` scores it on 12 questions, including 2 it should refuse.

Guardrails: one `SELECT` only, read-only database, no file or network access from queries, a 200-row limit and a 10-second timeout.

## Definitions and limits

- **Approved spend:** purchases with no error, excluding refunds.
- **Failed:** any value in the source `Errors?` column. I assume these payments did not go through.
- **Recovered:** a successful purchase on the same card at the same merchant within 24 hours. The amount can differ, and 16% of *successful* purchases are also followed by another within 24 hours, so some "recovery" is just normal repeat buying. True loss could be higher than shown.
- **Duplicates:** 66 rows identical in every column were removed. Times are only to the minute, so a few may have been real repeat purchases.
- Merchant IDs are anonymous, and category names are simplified from standard merchant category codes.
