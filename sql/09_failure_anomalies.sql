-- Q9. Which category-months had an unusual failure rate?
-- Flags |z| >= 3 using binomial standard error, so big categories are not over-flagged.
-- About 0.3% of rows would be flagged by chance alone; treat flags as prompts to investigate.
-- Skills: window aggregates, statistics in SQL
WITH monthly AS (
  SELECT f.month_start, d.category, COUNT(*) AS n, SUM(CASE WHEN f.is_failed THEN 1 ELSE 0 END) AS failed
  FROM mpa.fact_transactions AS f
  JOIN mpa.dim_mcc AS d ON f.mcc = d.mcc
  WHERE f.txn_year IN (2018, 2019) AND NOT f.is_refund
  GROUP BY f.month_start, d.category
),
baseline AS (
  SELECT *, 1.0 * SUM(failed) OVER (PARTITION BY category) / SUM(n) OVER (PARTITION BY category) AS base_rate
  FROM monthly
),
scored AS (
  SELECT *, (1.0 * failed / n - base_rate) / NULLIF(SQRT(base_rate * (1 - base_rate) / n), 0) AS z_score
  FROM baseline
  WHERE n >= 1000
)
SELECT
  month_start, category, n AS transactions, failed,
  ROUND(100.0 * failed / n, 2)                                             AS failure_rate_pct,
  ROUND(100.0 * base_rate, 2)                                              AS category_baseline_pct,
  ROUND(z_score, 2)                                                        AS z_score
FROM scored
WHERE ABS(z_score) >= 3
ORDER BY ABS(z_score) DESC
