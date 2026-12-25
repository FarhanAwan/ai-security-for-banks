-- Lesson 13, Task 2: questions to your own log. Run them one by one.
USE AIL_DEV_BANKDEF;

-- 1. How far back can you look?
SELECT log_name, COUNT(*) AS events, DATEDIFF(day, MIN(utc), MAX(utc)) AS days_back
FROM detect.event_log GROUP BY log_name;

-- 2. Who fills the Application log?
SELECT TOP (5) event_id, COUNT(*) AS events,
       CAST(100.0 * COUNT(*) / SUM(COUNT(*)) OVER () AS decimal(4,1)) AS percent_of_log
FROM detect.event_log WHERE log_name = 'Application'
GROUP BY event_id ORDER BY events DESC;

-- 3. How many events stand under the wrong date if you forget the time zone?
--    The difference is calculated once, not per row: AT TIME ZONE is slow (it took minutes on 97,000 rows).
--    One number is enough because Pakistan has no summer time. In a country that has it, this would be wrong.
DECLARE @now datetime2 = SYSUTCDATETIME();
DECLARE @minutes int = DATEDIFF(minute, @now, CAST(@now AT TIME ZONE 'UTC' AT TIME ZONE 'Pakistan Standard Time' AS datetime2));
SELECT @minutes AS minutes_ahead, COUNT(*) AS events,
       SUM(CASE WHEN CAST(utc AS date) <> CAST(DATEADD(minute, @minutes, utc) AS date) THEN 1 ELSE 0 END) AS other_date_in_karachi
FROM detect.event_log;

-- 4. Is anything missing? Two orders on purpose: by number for holes and for the clock, by time for silences.
SELECT log_name,
       SUM(CASE WHEN next_id > record_id + 1 THEN 1 ELSE 0 END) AS holes_in_numbers,
       SUM(CASE WHEN next_by_number < DATEADD(minute, -1, utc) THEN 1 ELSE 0 END) AS clock_goes_back,
       SUM(CASE WHEN next_by_time > DATEADD(hour, 6, utc) THEN 1 ELSE 0 END) AS silences_over_6h
FROM (SELECT log_name, utc, record_id,
             LEAD(record_id) OVER (PARTITION BY log_name ORDER BY record_id) AS next_id,
             LEAD(utc) OVER (PARTITION BY log_name ORDER BY record_id) AS next_by_number,
             LEAD(utc) OVER (PARTITION BY log_name ORDER BY utc) AS next_by_time
      FROM detect.event_log) AS x
GROUP BY log_name;
