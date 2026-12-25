-- Sign 7: the receiver was paid for the first time 1 to 7 days ago. For thieves who come early and wait.
DELETE score.hits WHERE sign = 'new_this_week';
INSERT score.hits (sign, transfer_id)
SELECT 'new_this_week', t.transfer_id
FROM score.transfers t
JOIN score.first_paid f ON f.account_id = t.account_id AND f.to_account = t.to_account
WHERE f.first_at <= DATEADD(HOUR, -24, t.at) AND f.first_at > DATEADD(DAY, -7, t.at)
  AND t.to_account NOT IN (SELECT account_id FROM score.companies);
EXEC score.both_numbers 'new_this_week';
