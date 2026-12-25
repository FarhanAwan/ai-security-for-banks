-- Lesson 14, Task 6: which steps of the attacker's diary left a trace in our logs?
USE AIL_DEV_BANKDEF;
SELECT d.technique, d.target, CASE WHEN EXISTS (
        SELECT 1 FROM detect.exercise AS e WHERE e.data_set = 'recording' AND (
               (d.technique = 'T1110.003' AND e.event_id = 4625 AND e.target_user = d.target)
            OR (d.technique = 'T1558.003' AND e.event_id = 4769 AND e.service_name = d.target)
            OR (d.technique = 'T1135'     AND e.event_id = 5140 AND e.computer = d.target)
            OR (d.technique = 'T1021.006' AND e.event_id = 4688 AND e.computer = d.target AND e.process LIKE '%\wsmprovhost.exe'))
    ) THEN 1 ELSE 0 END AS seen
INTO #steps FROM detect.diary AS d;

SELECT technique, COUNT(*) AS steps, SUM(seen) AS seen, COUNT(*) - SUM(seen) AS no_trace FROM #steps GROUP BY technique ORDER BY technique;
SELECT technique, target FROM #steps WHERE seen = 0;
SELECT COUNT(*) AS events_from_WEC FROM detect.exercise WHERE data_set = 'recording' AND computer = 'WEC';
DROP TABLE #steps;
