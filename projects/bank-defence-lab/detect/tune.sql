-- Lesson 13, Task 4: four rules on the same real System log, from noisy to narrow.
USE AIL_DEV_BANKDEF;
SET NOCOUNT ON;
DECLARE @days float = (SELECT COUNT(DISTINCT CAST(utc AS date)) FROM detect.event_log WHERE log_name = 'System');
WITH bad AS (          -- warnings, errors, critical
    SELECT CAST(utc AS date) AS day, source, event_id FROM detect.event_log
    WHERE log_name = 'System' AND level_no IN (1, 2, 3)
), kinds AS (          -- each kind counts once a day
    SELECT DISTINCT day, source, event_id FROM bad
), seen AS (
    SELECT *, LAG(day) OVER (PARTITION BY source, event_id ORDER BY day) AS last_time FROM kinds
), result AS (
    SELECT 1 AS nr, 'every warning and error' AS rule_name, COUNT(*) AS alerts FROM bad
    UNION ALL SELECT 2, 'one alert per kind and day', COUNT(*) FROM kinds
    UNION ALL SELECT 3, 'a kind not seen for 14 days', COUNT(*) FROM seen
              WHERE last_time IS NULL OR DATEDIFF(day, last_time, day) > 14
    UNION ALL SELECT 4, 'short list: 41, 104, 6008, 7045', COUNT(*) FROM detect.event_log
              WHERE log_name = 'System' AND ((event_id = 41 AND source = 'Microsoft-Windows-Kernel-Power') OR (event_id = 104 AND source = 'Microsoft-Windows-Eventlog')
                 OR (event_id = 6008 AND source = 'EventLog') OR (event_id = 7045 AND source = 'Service Control Manager'))
)
SELECT nr, rule_name, alerts, CAST(alerts / @days AS decimal(9,1)) AS per_day FROM result ORDER BY nr;
