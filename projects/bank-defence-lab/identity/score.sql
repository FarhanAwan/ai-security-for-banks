-- What each rule saw on the day of the attacks. The rules never look into signin_truth, only this score does.
--   sqlcmd -S localhost -E -d AIL_DEV_BANKDEF -W -i score.sql
SET NOCOUNT ON;
SELECT 'rule 1: per account' AS rule_name, account AS who, most_in_10_min, first_at FROM ident.alarm_account
UNION ALL SELECT 'rule 2: per source', source, most_in_10_min, first_at FROM ident.alarm_source
UNION ALL SELECT 'rule 3: did they get in?', source, most_in_10_min, first_at FROM ident.alarm_source_better
ORDER BY rule_name, who;
SELECT hour_utc, accounts, sources INTO #slow FROM ident.alarm_slow;       -- worked out once, used twice
SELECT TOP (3) 'rule 4: whole bank' AS rule_name, hour_utc, accounts, sources FROM #slow ORDER BY hour_utc;
SELECT 'rows of rule 4' AS what, COUNT(*) AS hours FROM #slow;
SELECT s.at_utc, s.source, s.account AS got_in_from_there FROM ident.signin s
WHERE s.ok = 1 AND s.source IN (SELECT source FROM ident.alarm_source_better);
