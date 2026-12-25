-- 4. Can they get there? An unknown reach counts like the internet, until somebody has looked.
SELECT TOP (20) role, cve, product, machines, cvss, epss, in_kev, reach, loss
FROM vuln.job
ORDER BY CASE reach WHEN 'internet' THEN 1 WHEN 'unknown' THEN 1 WHEN 'inside' THEN 2 ELSE 3 END,
         in_kev DESC,
         CASE WHEN epss IS NULL THEN 0 ELSE 1 END, epss DESC, cvss DESC,
         cve, role;
