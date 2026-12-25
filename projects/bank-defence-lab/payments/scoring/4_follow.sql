-- One customer calls: "These payments are not mine." Where did the money go, and who else pays the same people?
-- @now is the time of the call. Nothing after it may be used.
CREATE OR ALTER PROCEDURE score.follow @caller varchar(10), @now datetime2(0) AS
SET NOCOUNT ON;
DECLARE @new int = 1, @step int = 0;
SELECT t.account_id, t.to_account, t.amount, t.at, IIF(f.first_at > DATEADD(DAY, -3, @now), 1, 0) AS first_time
INTO #night                                                   -- the payments of the last 24 hours, without companies
FROM score.transfers t JOIN score.first_paid f ON f.account_id = t.account_id AND f.to_account = t.to_account
WHERE t.at BETWEEN DATEADD(HOUR, -24, @now) AND @now AND t.to_account NOT IN (SELECT account_id FROM score.companies);
DELETE score.trail;
INSERT score.trail VALUES (@caller, 0, 'robbed', NULL);
WHILE @new > 0 AND @step < 10
BEGIN
    SET @step += 1;
    -- a) whom did the robbed customers pay for the first time?
    INSERT score.trail SELECT n.to_account, @step, 'receiver', MIN(n.at)
    FROM #night n JOIN score.trail x ON x.account_id = n.account_id AND x.role = 'robbed'
    WHERE n.first_time = 1 AND n.to_account NOT IN (SELECT account_id FROM score.trail) GROUP BY n.to_account;
    SET @new = @@ROWCOUNT;
    -- b) forward: where did a receiver send money within 60 minutes after some came in?
    INSERT score.trail SELECT o.to_account, @step, 'receiver', MIN(o.at)
    FROM #night o JOIN score.trail x ON x.account_id = o.account_id AND x.role = 'receiver'
    WHERE o.to_account NOT IN (SELECT account_id FROM score.trail)
      AND EXISTS (SELECT 1 FROM #night i WHERE i.to_account = o.account_id AND i.at BETWEEN DATEADD(MINUTE, -60, o.at) AND o.at) GROUP BY o.to_account;
    SET @new += @@ROWCOUNT;
    -- c) back: who else paid a receiver for the first time? If money had just come in there, it is one more receiver.
    --    If not, it is probably one more robbed customer, who may still be asleep.
    INSERT score.trail SELECT p.account_id, @step, IIF(MIN(i.at) IS NULL, 'robbed', 'receiver'), MIN(i.at)
    FROM (SELECT DISTINCT n.account_id, n.at FROM #night n JOIN score.trail x ON x.account_id = n.to_account AND x.role = 'receiver'
          WHERE n.first_time = 1 AND n.account_id NOT IN (SELECT account_id FROM score.trail)) p
    LEFT JOIN #night i ON i.to_account = p.account_id AND i.first_time = 1 AND i.at BETWEEN DATEADD(MINUTE, -60, p.at) AND p.at
    GROUP BY p.account_id;
    SET @new += @@ROWCOUNT;
END;
SELECT step, SUM(IIF(role = 'robbed', 1, 0)) AS probably_robbed,
       SUM(IIF(role = 'receiver' AND account_id NOT LIKE 'OTHER%', 1, 0)) AS receivers_with_us, SUM(IIF(account_id LIKE 'OTHER%', 1, 0)) AS at_other_banks
FROM score.trail GROUP BY step ORDER BY step;
SELECT TOP (8) x.account_id, x.step, i.payers, i.came_in / 1000 AS in_thousand, COALESCE(o.went_out, 0) / 1000 AS out_thousand,
       (i.came_in - COALESCE(o.went_out, 0)) / 1000 AS still_here, DATEDIFF(MINUTE, i.first_in, o.first_out) AS minutes_to_first_out
FROM score.trail x
CROSS APPLY (SELECT COUNT(DISTINCT account_id) payers, SUM(amount) came_in, MIN(at) first_in FROM #night WHERE to_account = x.account_id) i
OUTER APPLY (SELECT SUM(amount) went_out, MIN(at) first_out FROM #night WHERE account_id = x.account_id) o
WHERE x.role = 'receiver' AND x.account_id NOT LIKE 'OTHER%' ORDER BY i.came_in DESC, x.account_id;
