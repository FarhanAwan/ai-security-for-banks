-- Lesson 16: small helpers, and the two numbers.
CREATE OR ALTER VIEW score.first_paid AS                     -- when did this customer pay this receiver for the first time?
SELECT account_id, to_account, MIN(at) AS first_at
FROM score.transfers GROUP BY account_id, to_account;
GO
-- From here on we read score.truth. Only for counting: a sign must never look there.
CREATE OR ALTER VIEW score.payments AS                       -- every payment with its week and the true answer
SELECT t.*, w.week, r.kind, r.story
FROM score.transfers t
JOIN score.truth r ON r.transfer_id = t.transfer_id
JOIN score.weeks w ON t.at >= w.from_day AND t.at < w.to_day;
GO
CREATE OR ALTER VIEW score.scored AS                         -- the sum of the points, with its reasons
SELECT t.transfer_id, COALESCE(SUM(p.points), 0) AS score, STRING_AGG(p.sign, ', ') WITHIN GROUP (ORDER BY p.points DESC, p.sign) AS reasons
FROM score.transfers t
LEFT JOIN score.hits h   ON h.transfer_id = t.transfer_id
LEFT JOIN score.points p ON p.sign = h.sign
GROUP BY t.transfer_id;
GO
CREATE OR ALTER PROCEDURE score.both_numbers @sign varchar(20) AS   -- one sign alone
SELECT p.week,
       COUNT(DISTINCT CASE WHEN p.kind = 'stolen' AND h.sign IS NOT NULL THEN p.account_id END) AS stolen_caught,
       COUNT(DISTINCT CASE WHEN p.kind = 'stolen' THEN p.account_id END)                        AS stolen_all,
       COUNT(DISTINCT CASE WHEN p.kind = 'honest' AND h.sign IS NOT NULL THEN p.account_id END) AS honest_stopped,
       COUNT(DISTINCT CASE WHEN p.kind = 'honest' THEN p.account_id END)                        AS honest_all
FROM score.payments p
LEFT JOIN score.hits h ON h.transfer_id = p.transfer_id AND h.sign = @sign
WHERE p.week <> 'history'
GROUP BY p.week ORDER BY p.week DESC;
GO
-- All signs together, stop from this score on. For one week only: EXEC score.at_level 70, 'tune'
CREATE OR ALTER PROCEDURE score.at_level @level int, @week varchar(10) = NULL AS
WITH x AS (
    SELECT p.*, s.score,
           MIN(CASE WHEN s.score >= @level THEN p.at END) OVER (PARTITION BY p.week, p.account_id, p.kind) AS first_stop
    FROM score.payments p JOIN score.scored s ON s.transfer_id = p.transfer_id
    WHERE p.week <> 'history' AND (@week IS NULL OR p.week = @week))
SELECT week, @level AS level,
       COUNT(DISTINCT CASE WHEN kind = 'stolen' AND score >= @level THEN account_id END) AS stolen_caught,
       COUNT(DISTINCT CASE WHEN kind = 'stolen' THEN account_id END)                     AS stolen_all,
       COUNT(DISTINCT CASE WHEN kind = 'honest' AND score >= @level THEN account_id END) AS honest_stopped,
       SUM(CASE WHEN kind = 'stolen' AND (first_stop IS NULL OR at < first_stop) THEN amount ELSE 0 END) / 1000 AS stolen_gone_thousand,
       SUM(CASE WHEN kind = 'stolen' THEN amount ELSE 0 END) / 1000                      AS stolen_sum_thousand
FROM x GROUP BY week ORDER BY week DESC;
