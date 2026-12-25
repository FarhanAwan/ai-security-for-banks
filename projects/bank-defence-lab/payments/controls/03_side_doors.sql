-- What changed without going through the door? Run it every day, as ctl_audit. An empty answer is the good answer.
SET NOCOUNT ON;

-- 1. Each limit must be the newest request that was put into force for this account
SELECT 'limit without its request' AS finding, l.account AS what, CONCAT('limit ', l.limit_pkr, ', newest request says ', n.new_limit) AS facts
FROM   ctl.customer_limit l
OUTER APPLY (SELECT TOP (1) r.request_id, r.new_limit FROM ctl.request r
             WHERE  r.account = l.account AND r.applied_at IS NOT NULL
             ORDER BY r.applied_at DESC, r.request_id DESC) n
WHERE  n.request_id IS NULL OR n.request_id <> l.request_id OR n.new_limit <> l.limit_pkr

UNION ALL
-- 2. Each approval must stand in the log: this checker, this request, this amount, and no change after it
SELECT 'approval without a log line', CONCAT('request ', r.request_id), CONCAT('approved_by ', r.approved_by, ', limit ', r.new_limit)
FROM   ctl.request r
WHERE  r.approved_by IS NOT NULL
  AND  NOT EXISTS (SELECT 1 FROM ctl.admin_log g
                   WHERE  g.action = 'approve' AND g.result = 'approved' AND g.person_id = r.approved_by
                     AND  g.target = CONCAT('request ', r.request_id)
                     AND  g.detail = CONCAT('saw ', r.account, ' to ', r.new_limit)
                     AND  NOT EXISTS (SELECT 1 FROM ctl.admin_log c WHERE c.target = g.target AND c.action = 'change' AND c.seq > g.seq))

UNION ALL
-- 3. Are the guards still at their posts? A constraint that was off for a minute stays "not trusted"
--    (only on or off: a trigger or a procedure with new text inside is not noticed here)
SELECT 'guard is off or missing', w.name, CASE WHEN w.gone = 1 THEN 'missing' ELSE 'switched off, or on again without a check of the rows' END
FROM  (SELECT g.name, CASE WHEN c.object_id IS NULL AND t.object_id IS NULL THEN 1 ELSE 0 END AS gone,
              CASE WHEN c.is_disabled = 1 OR c.is_not_trusted = 1 OR t.is_disabled = 1 THEN 1 ELSE 0 END AS weak
       FROM  (VALUES ('two_people'), ('whole_approval'), ('apply_approved'), ('changed_request'), ('log_only_grows')) g(name)
       LEFT JOIN sys.check_constraints c ON c.name = g.name AND c.schema_id = SCHEMA_ID('ctl')
       LEFT JOIN sys.triggers t          ON t.name = g.name AND OBJECT_SCHEMA_NAME(t.parent_id) = 'ctl') w
WHERE  w.gone = 1 OR w.weak = 1;
