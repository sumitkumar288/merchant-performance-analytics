-- Q10. Can we trust the data? Each row is a check; issues should be 0.
-- Skills: UNION ALL, anti-join, reconciliation
SELECT 'Every raw row is loaded or a removed duplicate' AS check_name,
       MAX(ABS(raw_rows - duplicate_rows_removed - loaded_rows)) AS issues FROM mpa.load_audit
UNION ALL
SELECT 'Row count matches the load audit',
       ABS((SELECT COUNT(*) FROM mpa.fact_transactions) - (SELECT MAX(loaded_rows) FROM mpa.load_audit))
UNION ALL
SELECT 'Missing key fields', COUNT(*) FROM mpa.fact_transactions
 WHERE card_id IS NULL OR merchant_id IS NULL OR mcc IS NULL OR txn_ts IS NULL OR amount IS NULL OR is_fraud IS NULL
UNION ALL
SELECT 'Category codes missing from lookup', COUNT(*) FROM mpa.fact_transactions AS f
  LEFT JOIN mpa.dim_mcc AS d ON f.mcc = d.mcc WHERE d.mcc IS NULL
UNION ALL
SELECT 'Unknown payment channel', COUNT(*) FROM mpa.fact_transactions WHERE channel NOT IN ('Chip', 'Swipe', 'Online')
UNION ALL
SELECT 'Failed payments without a reason', COUNT(*) FROM mpa.fact_transactions WHERE is_failed AND failure_reason IS NULL
UNION ALL
SELECT 'Refund flag disagrees with amount sign', COUNT(*) FROM mpa.fact_transactions WHERE is_refund <> (amount < 0)
