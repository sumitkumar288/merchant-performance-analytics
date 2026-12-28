-- Q7. Which established merchants lost the most spend in 2019?
-- At least 200 purchases in 2018, so small-sample noise is not mistaken for decline.
-- Skills: chained CTEs, self-comparison over time, thresholding
WITH yearly AS (
  SELECT
    merchant_id, mcc,
    SUM(CASE WHEN txn_year = 2018 THEN 1 ELSE 0 END)                       AS purchases_2018,
    SUM(CASE WHEN txn_year = 2019 THEN 1 ELSE 0 END)                       AS purchases_2019,
    SUM(CASE WHEN txn_year = 2018 THEN amount ELSE 0 END)                  AS spend_2018,
    SUM(CASE WHEN txn_year = 2019 THEN amount ELSE 0 END)                  AS spend_2019
  FROM mpa.fact_transactions
  WHERE txn_year IN (2018, 2019) AND NOT is_failed AND NOT is_refund
  GROUP BY merchant_id, mcc
),
established AS (
  SELECT * FROM yearly WHERE purchases_2018 >= 200 AND spend_2018 > 0
)
SELECT
  e.merchant_id,
  d.category,
  e.purchases_2018,
  e.purchases_2019,
  ROUND(e.spend_2018, 2)                                                   AS spend_2018,
  ROUND(e.spend_2019, 2)                                                   AS spend_2019,
  ROUND(e.spend_2019 - e.spend_2018, 2)                                    AS spend_change,
  ROUND(100.0 * (e.spend_2019 / e.spend_2018 - 1), 1)                      AS spend_yoy_pct
FROM established AS e
JOIN mpa.dim_mcc AS d ON e.mcc = d.mcc
WHERE e.spend_2019 <= 0.8 * e.spend_2018
ORDER BY spend_change
