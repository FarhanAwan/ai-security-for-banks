-- Lesson 14, Task 2: look at the recording without any rule. Run the questions one by one.
USE AIL_DEV_BANKDEF;

-- 1. How big, how long, whose logs?
SELECT computer, COUNT(*) AS events, MIN(utc) AS first_utc, MAX(utc) AS last_utc
FROM detect.exercise WHERE data_set = 'recording' GROUP BY computer ORDER BY events DESC;

-- 2. What fills it?
SELECT TOP (3) source, event_id, COUNT(*) AS events
FROM detect.exercise WHERE data_set = 'recording' GROUP BY source, event_id ORDER BY events DESC;

-- 3. Every failed sign-in. Read the columns slowly: who asked, for whom, from which computer, which address?
SELECT utc, computer, subject_user, target_user, workstation, ip
FROM detect.exercise WHERE data_set = 'recording' AND event_id = 4625 ORDER BY line_no;

-- 4. Every service ticket, grouped.
SELECT service_name, encryption, COUNT(*) AS tickets
FROM detect.exercise WHERE data_set = 'recording' AND event_id = 4769 GROUP BY service_name, encryption ORDER BY encryption DESC, service_name;
