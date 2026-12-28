-- Q5. Why do payments fail, and how many customers come back?
-- Recovered = same card makes a successful purchase at the same merchant within 24h (1,440 minutes).
-- Amounts may differ, so this shows the customer returned, not that the same basket was bought.
-- Skills: window frame looking forward, multi-step CTE, CASE bucketing
WITH purchases AS (
  SELECT
    channel, amount, is_failed, failure_reason, txn_minute, txn_year,
    MIN(CASE WHEN NOT is_failed THEN txn_minute END) OVER (
      PARTITION BY card_id, merchant_id
      ORDER BY txn_minute, CASE WHEN is_failed THEN 0 ELSE 1 END
      ROWS BETWEEN 1 FOLLOWING AND UNBOUNDED FOLLOWING
    ) AS next_success_minute
  FROM mpa.fact_transactions
  WHERE txn_year IN (2019, 2020) AND NOT is_refund   -- 2020 only so late-December failures can recover
),
failures AS (
  SELECT
    channel, amount,
    CASE
      WHEN failure_reason LIKE '%Technical Glitch%'     THEN 'Technical glitch'
      WHEN failure_reason LIKE '%Insufficient Balance%' THEN 'Insufficient balance'
      WHEN failure_reason LIKE '%PIN%'                  THEN 'Bad PIN'
      ELSE 'Card details entry error'
    END AS reason,
    CASE WHEN next_success_minute - txn_minute <= 1440 THEN 1 ELSE 0 END AS recovered
  FROM purchases
  WHERE txn_year = 2019 AND is_failed
)
SELECT
  channel,
  reason,
  COUNT(*)                                                                 AS failures,
  ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY channel), 1)   AS share_of_channel_pct,
  ROUND(100.0 * SUM(recovered) / COUNT(*), 1)                              AS recovered_24h_pct,
  ROUND(SUM(amount), 2)                                                    AS failed_value,
  ROUND(SUM(CASE WHEN recovered = 0 THEN amount ELSE 0 END), 2)            AS unrecovered_value
FROM failures
GROUP BY channel, reason
ORDER BY unrecovered_value DESC
