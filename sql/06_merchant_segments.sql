-- Q6. How concentrated is spend, and how do high/medium/low value merchants differ?
-- Skills: NTILE, windowed share, segment profiling
WITH merchant AS (
  SELECT
    merchant_id,
    COUNT(*)                                                               AS transactions,
    SUM(CASE WHEN is_failed THEN 1 ELSE 0 END)                             AS failed,
    SUM(CASE WHEN NOT is_failed THEN amount ELSE 0 END)                    AS spend
  FROM mpa.fact_transactions
  WHERE txn_year = 2019 AND NOT is_refund
  GROUP BY merchant_id
),
scored AS (
  SELECT *, NTILE(10) OVER (ORDER BY spend DESC, merchant_id) AS decile
  FROM merchant
),
segmented AS (
  SELECT *,
    CASE WHEN decile = 1 THEN '1. High (top 10%)'
         WHEN decile <= 4 THEN '2. Medium (next 30%)'
         ELSE '3. Low (bottom 60%)' END AS segment
  FROM scored
)
SELECT
  segment,
  COUNT(*)                                                                 AS merchants,
  ROUND(SUM(spend), 2)                                                     AS spend_2019,
  ROUND(100.0 * SUM(spend) / SUM(SUM(spend)) OVER (), 2)                   AS share_of_spend_pct,
  ROUND(SUM(spend) / COUNT(*), 2)                                          AS spend_per_merchant,
  ROUND(100.0 * SUM(failed) / SUM(transactions), 2)                        AS failure_rate_pct
FROM segmented
GROUP BY segment
ORDER BY segment
