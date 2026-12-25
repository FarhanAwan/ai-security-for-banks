-- Sign 5: at least 20,000, and more than twice the largest payment of the last 28 days.
DELETE score.hits WHERE sign = 'large_amount';
INSERT score.hits (sign, transfer_id)
SELECT 'large_amount', t.transfer_id
FROM score.transfers t
WHERE t.amount >= 20000
  AND t.amount > 2 * COALESCE((SELECT MAX(old.amount) FROM score.transfers old
                               WHERE old.account_id = t.account_id
                                 AND old.at >= DATEADD(DAY, -28, t.at) AND old.at <= DATEADD(HOUR, -24, t.at)), 0);
EXEC score.both_numbers 'large_amount';
