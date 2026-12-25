-- 1. The score alone, as most scanners sort it.
SELECT TOP (20) role, cve, product, machines, cvss, epss, in_kev, reach, loss
FROM vuln.job
ORDER BY cvss DESC,
         cve, role;          -- the last two only make the order stable when everything else is equal
