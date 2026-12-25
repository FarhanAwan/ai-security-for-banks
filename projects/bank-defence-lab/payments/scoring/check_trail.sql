-- How good was the trail? Only for the lab: a real bank has no table with the answers.
SELECT x.role, COUNT(*) AS found, SUM(a.robbed) AS really_robbed, SUM(a.receiver) AS really_got_stolen_money
FROM score.trail x
CROSS APPLY (SELECT IIF(EXISTS (SELECT 1 FROM score.payments p WHERE p.kind = 'stolen' AND p.account_id = x.account_id), 1, 0) AS robbed,
                    IIF(EXISTS (SELECT 1 FROM score.payments p WHERE p.kind <> 'honest' AND p.to_account = x.account_id), 1, 0) AS receiver) a
GROUP BY x.role ORDER BY x.role DESC;
