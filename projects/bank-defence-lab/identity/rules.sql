-- Four rules against password guessing, as views on ident.signin. Safe to run again.
--   sqlcmd -S localhost -E -d AIL_DEV_BANKDEF -W -i rules.sql

-- Rule 1, the usual one: one ACCOUNT, 5 failures in 10 minutes.
CREATE OR ALTER VIEW ident.alarm_account AS
SELECT f.account, MAX(w.failures) AS most_in_10_min, MIN(f.at_utc) AS first_at
FROM ident.failure f
CROSS APPLY (SELECT COUNT(*) AS failures FROM ident.failure x
             WHERE x.account = f.account AND x.at_utc > DATEADD(MINUTE, -10, f.at_utc) AND x.at_utc <= f.at_utc) w
WHERE w.failures >= 5
GROUP BY f.account;
GO
-- Rule 2: one SOURCE, 10 DIFFERENT accounts with a failure in 10 minutes.
CREATE OR ALTER VIEW ident.alarm_source AS
SELECT f.source, MAX(w.accounts) AS most_in_10_min, MIN(f.at_utc) AS first_at, MAX(f.at_utc) AS last_at
FROM ident.failure f
CROSS APPLY (SELECT COUNT(DISTINCT x.account) AS accounts FROM ident.failure x
             WHERE x.source = f.source AND x.at_utc > DATEADD(MINUTE, -10, f.at_utc) AND x.at_utc <= f.at_utc) w
WHERE w.accounts >= 10
GROUP BY f.source;
GO
-- Rule 3: like rule 2, but honest people get in soon after their mistake, and a stranger with a list doesn't.
-- The question is asked for each window of 10 minutes. Asked once per source, a branch's honest morning would hide a stranger in its evening.
CREATE OR ALTER VIEW ident.alarm_source_better AS
SELECT f.source, MAX(w.accounts) AS most_in_10_min, MIN(f.at_utc) AS first_at
FROM ident.failure f
CROSS APPLY (SELECT COUNT(DISTINCT x.account) AS accounts, COUNT(DISTINCT g.account) AS got_in_after
             FROM ident.failure x
             LEFT JOIN ident.signin g ON g.source = x.source AND g.account = x.account AND g.ok = 1
                                     AND g.at_utc BETWEEN x.at_utc AND DATEADD(MINUTE, 15, x.at_utc)
             WHERE x.source = f.source AND x.at_utc > DATEADD(MINUTE, -10, f.at_utc) AND x.at_utc <= f.at_utc) w
WHERE w.accounts >= 10 AND w.got_in_after * 2 < w.accounts
GROUP BY f.source;
GO
-- Rule 4, for the slow one: the WHOLE BANK, 60 minutes back from each failure. Only failures from an address where this account never got in
-- on the days before. The result is shown per hour: the highest number that a window ending in this hour had.
CREATE OR ALTER VIEW ident.alarm_slow AS
WITH strange AS (
    SELECT f.id, f.at_utc, f.account, f.source
    FROM ident.failure f
    WHERE NOT EXISTS (SELECT 1 FROM ident.signin g WHERE g.account = f.account AND g.source = f.source AND g.ok = 1 AND g.at_utc < CAST(f.at_utc AS date))
)
SELECT DATEADD(HOUR, DATEDIFF(HOUR, 0, s.at_utc), 0) AS hour_utc, MAX(w.accounts) AS accounts, MAX(w.sources) AS sources
FROM strange s
CROSS APPLY (SELECT COUNT(DISTINCT x.account) AS accounts, COUNT(DISTINCT x.source) AS sources
             FROM strange x WHERE x.at_utc > DATEADD(MINUTE, -60, s.at_utc) AND x.at_utc <= s.at_utc) w
WHERE w.accounts >= 8
GROUP BY DATEADD(HOUR, DATEDIFF(HOUR, 0, s.at_utc), 0);
GO
