-- Q3. Who are the top 10 merchants in each category group, and how concentrated is it?
-- Skills: RANK, PARTITION BY, windowed share, QUALIFY
WITH merchant AS (
  SELECT d.category_group, d.category, f.merchant_id, COUNT(*) AS purchases, SUM(f.amount) AS spend
  FROM mpa.fact_transactions AS f
  JOIN mpa.dim_mcc AS d ON f.mcc = d.mcc
  WHERE f.txn_year = 2019 AND NOT f.is_failed AND NOT f.is_refund
  GROUP BY d.category_group, d.category, f.merchant_id
)
SELECT
  category_group,
  RANK() OVER (PARTITION BY category_group ORDER BY spend DESC)            AS spend_rank,
  merchant_id,
  category,
  purchases,
  ROUND(spend, 2)                                                          AS spend_2019,
  ROUND(100.0 * spend / SUM(spend) OVER (PARTITION BY category_group), 2)  AS share_of_group_pct
FROM merchant
WHERE spend > 0
QUALIFY RANK() OVER (PARTITION BY category_group ORDER BY spend DESC) <= 10
ORDER BY category_group, spend_rank
