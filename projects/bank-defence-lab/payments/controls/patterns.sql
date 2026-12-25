-- Two people can agree to cheat. Then only patterns help: who approves whom, how often, how fast?
SET NOCOUNT ON;
SELECT   m.name AS maker, c.name AS checker, COUNT(*) AS approvals,
         MIN(DATEDIFF(second, r.made_at, r.approved_at)) AS fastest_seconds,
         SUM(r.new_limit) AS total
FROM     ctl.request r
JOIN     ctl.staff m ON m.person_id = r.made_by
JOIN     ctl.staff c ON c.person_id = r.approved_by
GROUP BY m.name, c.name
ORDER BY approvals DESC;
