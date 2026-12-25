-- Two alarms for the portal. Run them every minute; a row is an alarm.
--   sqlcmd -S localhost -E -d AIL_DEV_BANKDEF -W -i alarm.sql
SET NOCOUNT ON;

-- 1. Somebody is trying record numbers: one customer, many DIFFERENT records refused.
SELECT 'record search' AS alarm, customer_id, COUNT(DISTINCT record_id) AS different_records,
       DATEDIFF(SECOND, MIN(at_utc), MAX(at_utc)) AS within_seconds
FROM portal.audit
WHERE action = 'statement_refused' AND at_utc >= DATEADD(MINUTE, -5, SYSUTCDATETIME())
GROUP BY customer_id
HAVING COUNT(DISTINCT record_id) >= 5;

-- 2. The repaired portal has no reason for a syntax error. One is enough to look.
SELECT 'database error' AS alarm, at_utc, LEFT(detail, 90) AS detail
FROM portal.audit
WHERE action = 'database_error' AND at_utc >= DATEADD(MINUTE, -5, SYSUTCDATETIME());
