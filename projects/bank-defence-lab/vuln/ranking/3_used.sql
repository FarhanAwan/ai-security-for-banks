-- 3. First what was really used in attacks (KEV), then the forecast.
SELECT TOP (20) role, cve, product, machines, cvss, epss, in_kev, reach, loss
FROM vuln.job
ORDER BY in_kev DESC,
         CASE WHEN epss IS NULL THEN 0 ELSE 1 END, epss DESC, cvss DESC,
         cve, role;
