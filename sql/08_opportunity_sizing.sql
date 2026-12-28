-- Q8. If we could cut fixable failures, where is the most spend to win back?
-- Fixable = technical glitches + online card-detail entry errors.
-- ASSUMPTION: 25% of unrecovered fixable value can be won back. Change it below to test sensitivity.
-- Skills: reusing window logic, scenario modelling, ranking
WITH purchases AS (
  SELECT
    mcc, channel, amount, is_failed, failure_reason, txn_minute, txn_year,
    MIN(CASE WHEN NOT is_failed THEN txn_minute END) OVER (
      PARTITION BY card_id, merchant_id
      ORDER BY txn_minute, CASE WHEN is_failed THEN 0 ELSE 1 END
      ROWS BETWEEN 1 FOLLOWING AND UNBOUNDED FOLLOWING
    ) AS next_success_minute
  FROM mpa.fact_transactions
  WHERE txn_year IN (2019, 2020) AND NOT is_refund
),
fixable AS (
  SELECT
    mcc, amount,
    CASE WHEN failure_reason LIKE '%Technical Glitch%' THEN 'Technical glitch'
         ELSE 'Online card details entry error' END AS lever
  FROM purchases
  WHERE txn_year = 2019 AND is_failed
    AND (next_success_minute IS NULL OR next_success_minute - txn_minute > 1440)
    AND (failure_reason LIKE '%Technical Glitch%'
         OR (channel = 'Online' AND (failure_reason LIKE '%Card Number%' OR failure_reason LIKE '%CVV%'
             OR failure_reason LIKE '%Expiration%' OR failure_reason LIKE '%Zipcode%')))
)
SELECT
  x.lever,
  d.category,
  COUNT(*)                                                                 AS unrecovered_failures,
  ROUND(SUM(x.amount), 2)                                                  AS unrecovered_value,
  ROUND(0.25 * SUM(x.amount), 2)                                           AS win_back_at_25pct,
  RANK() OVER (ORDER BY SUM(x.amount) DESC)                                AS priority
FROM fixable AS x
JOIN mpa.dim_mcc AS d ON x.mcc = d.mcc
GROUP BY x.lever, d.category
ORDER BY priority
