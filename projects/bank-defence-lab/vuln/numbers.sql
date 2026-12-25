-- The world of all published holes, in four numbers. Needs the complete lists (load.py without --extract).
SELECT COUNT(*)                                          AS holes_with_forecast,
       SUM(CASE WHEN e.epss >= 0.1 THEN 1 ELSE 0 END)    AS forecast_10_percent_or_more,
       SUM(CASE WHEN k.cve IS NOT NULL THEN 1 ELSE 0 END) AS really_used,
       SUM(CASE WHEN k.cve IS NOT NULL AND e.epss < 0.1 THEN 1 ELSE 0 END) AS really_used_but_forecast_below_10
FROM vuln.epss AS e
LEFT JOIN vuln.kev AS k ON k.cve = e.cve;
