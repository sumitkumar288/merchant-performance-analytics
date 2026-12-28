-- Q2. Which categories grew or shrank in 2019, and was it more purchases or bigger tickets?
-- volume_effect + ticket_effect = spend_change (exactly)
-- Skills: JOIN, pivot with CASE, root-cause decomposition
WITH yearly AS (
  SELECT
    d.category_group,
    d.category,
    SUM(CASE WHEN f.txn_year = 2018 THEN 1 ELSE 0 END)        AS n_2018,
    SUM(CASE WHEN f.txn_year = 2019 THEN 1 ELSE 0 END)        AS n_2019,
    SUM(CASE WHEN f.txn_year = 2018 THEN f.amount ELSE 0 END) AS spend_2018,
    SUM(CASE WHEN f.txn_year = 2019 THEN f.amount ELSE 0 END) AS spend_2019
  FROM mpa.fact_transactions AS f
  JOIN mpa.dim_mcc AS d ON f.mcc = d.mcc
  WHERE f.txn_year IN (2018, 2019) AND NOT f.is_failed AND NOT f.is_refund
  GROUP BY d.category_group, d.category
)
SELECT
  category_group,
  category,
  n_2018,
  n_2019,
  ROUND(spend_2018, 2)                                                     AS spend_2018,
  ROUND(spend_2019, 2)                                                     AS spend_2019,
  ROUND(spend_2019 - spend_2018, 2)                                        AS spend_change,
  ROUND(100.0 * (spend_2019 / spend_2018 - 1), 2)                          AS spend_yoy_pct,
  ROUND((n_2019 - n_2018) * spend_2018 / n_2018, 2)                        AS volume_effect,
  ROUND(spend_2019 - n_2019 * spend_2018 / n_2018, 2)                      AS ticket_effect
FROM yearly
WHERE n_2018 > 0 AND n_2019 > 0
ORDER BY spend_change DESC
