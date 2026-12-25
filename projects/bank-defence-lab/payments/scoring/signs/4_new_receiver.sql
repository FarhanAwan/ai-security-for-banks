-- Sign 4: this customer paid this receiver for the first time less than 24 hours ago.
-- Companies that the bank has checked don't count: a first electricity bill is no sign of anything.
DELETE score.hits WHERE sign = 'new_receiver';
INSERT score.hits (sign, transfer_id)
SELECT 'new_receiver', t.transfer_id
FROM score.transfers t
JOIN score.first_paid f ON f.account_id = t.account_id AND f.to_account = t.to_account
WHERE f.first_at > DATEADD(HOUR, -24, t.at)
  AND t.to_account NOT IN (SELECT account_id FROM score.companies);
EXEC score.both_numbers 'new_receiver';
