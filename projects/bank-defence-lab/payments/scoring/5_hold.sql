-- Money comes in from a new payer, and most of it leaves again within 60 minutes. Let it wait, and look again at the end of the wait.
-- What the rule can't see: money from a payer who is already known, and money that leaves in small pieces or after more than 60 minutes.
DROP TABLE IF EXISTS #waiting;
SELECT DISTINCT p.transfer_id, p.account_id, p.to_account, p.amount, p.at, p.kind
INTO #waiting
FROM score.payments p
JOIN score.transfers i  ON i.to_account = p.account_id AND i.at BETWEEN DATEADD(MINUTE, -60, p.at) AND p.at AND p.amount BETWEEN 0.8 * i.amount AND i.amount
JOIN score.first_paid f ON f.account_id = i.account_id AND f.to_account = i.to_account AND f.first_at > DATEADD(HOUR, -24, i.at)
WHERE p.week = 'tune';
-- All stolen money that was passed on in this week, also what never had to wait.
DECLARE @all int, @sum int;
SELECT @all = COUNT(*), @sum = SUM(amount) FROM score.payments WHERE week = 'tune' AND kind = 'passed on';
WITH judged AS (
    SELECT w.*, h.minutes, (SELECT COUNT(*) FROM score.first_paid f          -- how many new payers does the account have when the wait ends?
                            WHERE f.to_account = w.account_id AND f.first_at BETWEEN DATEADD(HOUR, -24, w.at) AND DATEADD(MINUTE, h.minutes, w.at)) AS payers
    FROM #waiting w CROSS JOIN (VALUES (0), (15), (30), (60), (120), (240)) h(minutes))
SELECT minutes AS wait_minutes,
       SUM(IIF(kind = 'passed on' AND payers >= 3, 1, 0))                    AS stolen_stopped,
       SUM(IIF(kind = 'passed on', 1, 0))                                    AS stolen_waiting,
       @all                                                                  AS stolen_all,
       (@sum - SUM(IIF(kind = 'passed on' AND payers >= 3, amount, 0))) / 1000 AS still_gone_thousand,
       COUNT(DISTINCT IIF(kind = 'honest', account_id, NULL))                AS honest_who_wait,
       COUNT(DISTINCT IIF(kind = 'honest' AND payers >= 3, account_id, NULL)) AS honest_stopped
FROM judged GROUP BY minutes ORDER BY minutes;
