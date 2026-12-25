-- 5. Reach, proven use and loss together. "turn" says when: 1 today (repair it, or close the way to it),
--    2 this week, 3 this month, 4 next patch day, 5 after that.
SELECT TOP (20) t.turn, j.role, j.cve, j.product, j.machines, j.cvss, j.epss, j.in_kev, j.reach, j.loss
FROM vuln.job AS j
CROSS APPLY (SELECT CASE WHEN j.reach IN ('internet', 'unknown') THEN 1 ELSE 0 END AS open_to_all,
                    CASE WHEN j.loss  IN ('high', 'unknown')     THEN 1 ELSE 0 END AS hurts) AS x
CROSS APPLY (SELECT CASE
        WHEN j.reach = 'none'                      THEN 5       -- nobody gets there. Test it: the next firewall rule may change it
        WHEN x.open_to_all = 1 AND j.in_kev = 1    THEN 1
        WHEN x.hurts = 1       AND j.in_kev = 1    THEN 2
        WHEN x.open_to_all = 1 AND x.hurts = 1     THEN 2
        WHEN j.in_kev = 1                          THEN 3
        WHEN x.open_to_all = 1 OR  x.hurts = 1     THEN 3
        ELSE 4 END AS turn) AS t
ORDER BY t.turn,
         CASE j.loss WHEN 'unknown' THEN 0 WHEN 'high' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END,
         j.in_kev DESC,
         CASE WHEN j.epss IS NULL THEN 0 ELSE 1 END, j.epss DESC, j.cvss DESC,
         j.cve, j.role;
