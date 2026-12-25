-- Lesson 13, Task 5: failed sign-ins to SQL Server, first every one, then only bursts.
USE AIL_DEV_BANKDEF;
SELECT COUNT(*) AS failed_signins, COUNT(DISTINCT CONVERT(char(16), utc, 120) + source) AS minutes_with_a_failure
FROM detect.event_log WHERE event_id = 18456 AND source LIKE 'MSSQL%';

SELECT source, DATEADD(minute, 300, rang_at) AS karachi_time, failures
FROM detect.signin_bursts(5, 60) ORDER BY rang_at;
