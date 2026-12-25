-- Sign 6: in the last 24 hours at least three OTHER customers paid this receiver for the first time.
-- Look only back ("f.first_at < t.at"): everything after the payment is the future.
-- Companies are left out here too. Everybody pays the electricity company.
DELETE score.hits WHERE sign = 'many_new_payers';
INSERT score.hits (sign, transfer_id)
SELECT 'many_new_payers', t.transfer_id
FROM score.transfers t
JOIN score.first_paid f ON f.to_account = t.to_account AND f.account_id <> t.account_id
WHERE f.first_at >= DATEADD(HOUR, -24, t.at) AND f.first_at < t.at
  AND t.to_account NOT IN (SELECT account_id FROM score.companies)
GROUP BY t.transfer_id
HAVING COUNT(*) >= 3;
EXEC score.both_numbers 'many_new_payers';
