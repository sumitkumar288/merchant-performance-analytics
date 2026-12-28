-- Q4. Where do payments fail most? (category x channel, minimum 1,000 transactions)
-- Skills: JOIN, HAVING, index against the overall average
WITH overall AS (
  SELECT 1.0 * SUM(CASE WHEN is_failed THEN 1 ELSE 0 END) / COUNT(*) AS rate
  FROM mpa.fact_transactions
  WHERE txn_year = 2019 AND NOT is_refund
)
SELECT
  d.category_group,
  d.category,
  f.channel,
  COUNT(*)                                                                 AS transactions,
  SUM(CASE WHEN f.is_failed THEN 1 ELSE 0 END)                             AS failed,
  ROUND(100.0 * SUM(CASE WHEN f.is_failed THEN 1 ELSE 0 END) / COUNT(*), 2) AS failure_rate_pct,
  ROUND(SUM(CASE WHEN f.is_failed THEN 1 ELSE 0 END) / COUNT(*) / MAX(o.rate), 2) AS index_vs_average,
  ROUND(SUM(CASE WHEN f.is_failed THEN f.amount ELSE 0 END), 2)            AS failed_value
FROM mpa.fact_transactions AS f
JOIN mpa.dim_mcc AS d ON f.mcc = d.mcc
CROSS JOIN overall AS o
WHERE f.txn_year = 2019 AND NOT f.is_refund
GROUP BY d.category_group, d.category, f.channel
HAVING COUNT(*) >= 1000
ORDER BY failure_rate_pct DESC
