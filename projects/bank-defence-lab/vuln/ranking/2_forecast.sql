-- 2. The forecast: will somebody use it in the next 30 days?
SELECT TOP (20) role, cve, product, machines, cvss, epss, in_kev, reach, loss
FROM vuln.job
ORDER BY CASE WHEN epss IS NULL THEN 0 ELSE 1 END,      -- a hole without a forecast is new, not harmless: look at it first
         epss DESC, cvss DESC,
         cve, role;
