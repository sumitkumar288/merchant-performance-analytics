-- Q1. How are spend, volume, ticket size and failures moving month to month?
-- Skills: conditional aggregation, CTE, LAG
WITH monthly AS (
  SELECT
    month_start,
    COUNT(*)                                                               AS transactions,
    COUNT(DISTINCT card_id)                                                AS active_cards,
    COUNT(DISTINCT merchant_id)                                            AS active_merchants,
    SUM(CASE WHEN NOT is_failed AND NOT is_refund THEN amount ELSE 0 END)  AS approved_spend,
    SUM(CASE WHEN NOT is_failed AND NOT is_refund THEN 1 ELSE 0 END)       AS approved_purchases,
    SUM(CASE WHEN NOT is_failed AND is_refund THEN -amount ELSE 0 END)     AS refunds,
    SUM(CASE WHEN is_failed THEN 1 ELSE 0 END)                             AS failed_transactions
  FROM mpa.fact_transactions
  WHERE txn_year IN (2018, 2019)
  GROUP BY month_start
)
SELECT
  month_start,
  transactions,
  active_cards,
  active_merchants,
  ROUND(approved_spend, 2)                                                 AS approved_spend,
  ROUND(refunds, 2)                                                        AS refunds,
  ROUND(approved_spend / NULLIF(approved_purchases, 0), 2)                 AS avg_ticket,
  ROUND(100.0 * failed_transactions / transactions, 3)                     AS failure_rate_pct,
  ROUND(100.0 * (approved_spend / NULLIF(LAG(approved_spend) OVER (ORDER BY month_start), 0) - 1), 2)
                                                                           AS spend_mom_pct,
  ROUND(100.0 * (approved_spend / NULLIF(LAG(approved_spend, 12) OVER (ORDER BY month_start), 0) - 1), 2)
                                                                           AS spend_yoy_pct
FROM monthly
ORDER BY month_start
