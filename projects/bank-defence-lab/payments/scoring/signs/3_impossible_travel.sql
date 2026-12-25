-- Sign 3: the sign-in before this one was so far away that the trip needs more than 900 km per hour.
-- An unknown city gives no hit: unknown is not the same as impossible.
DELETE score.hits WHERE sign = 'impossible_travel';
INSERT score.hits (sign, transfer_id)
SELECT 'impossible_travel', t.transfer_id
FROM score.transfers t
JOIN score.signins s ON s.signin_id = t.signin_id
CROSS APPLY (SELECT TOP (1) b.city, b.at FROM score.signins b
             WHERE b.account_id = s.account_id AND b.ok = 1 AND b.city IS NOT NULL
               AND (b.at < s.at OR (b.at = s.at AND b.signin_id < s.signin_id))
             ORDER BY b.at DESC, b.signin_id DESC) before
JOIN score.places here  ON here.city = s.city
JOIN score.places there ON there.city = before.city
WHERE geography::Point(here.lat, here.lon, 4326).STDistance(geography::Point(there.lat, there.lon, 4326)) / 1000.0
      > 900.0 * DATEDIFF(MINUTE, before.at, s.at) / 60.0
  AND here.city <> there.city;
EXEC score.both_numbers 'impossible_travel';
