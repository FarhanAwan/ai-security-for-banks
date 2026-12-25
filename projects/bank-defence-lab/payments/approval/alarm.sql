-- Who is guessing? One wrong digit is normal. Many wrong codes over several payments in ten minutes are not.
SET NOCOUNT ON;
SELECT   t.customer_id,
         COUNT(*)                     AS refused,
         COUNT(DISTINCT t.payment_id) AS payments,
         DATEDIFF(second, MIN(t.at), MAX(t.at)) AS seconds
FROM     pay.try_log t
WHERE    t.result <> 'approved'
  AND    t.at > DATEADD(minute, -10, SYSUTCDATETIME())
GROUP BY t.customer_id
HAVING   COUNT(*) >= 5 AND COUNT(DISTINCT t.payment_id) >= 2;
