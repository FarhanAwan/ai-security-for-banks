-- Sign 2: five or more wrong passwords for this account in the 30 minutes before the sign-in.
DELETE score.hits WHERE sign = 'many_failures';
INSERT score.hits (sign, transfer_id)
SELECT 'many_failures', t.transfer_id
FROM score.transfers t
JOIN score.signins s ON s.signin_id = t.signin_id
WHERE (SELECT COUNT(*) FROM score.signins bad
       WHERE bad.account_id = t.account_id AND bad.ok = 0
         AND bad.at >= DATEADD(MINUTE, -30, s.at) AND bad.at < s.at) >= 5;
EXEC score.both_numbers 'many_failures';
