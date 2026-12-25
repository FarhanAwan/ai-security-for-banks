-- Sign 1: the payment comes from a device that this customer used for the first time less than 24 hours ago.
DELETE score.hits WHERE sign = 'new_device';
INSERT score.hits (sign, transfer_id)
SELECT 'new_device', t.transfer_id
FROM score.transfers t
JOIN score.signins s ON s.signin_id = t.signin_id
WHERE NOT EXISTS (SELECT 1 FROM score.signins old
                  WHERE old.account_id = t.account_id AND old.device_id = s.device_id
                    AND old.ok = 1 AND old.at <= DATEADD(HOUR, -24, t.at));
EXEC score.both_numbers 'new_device';
