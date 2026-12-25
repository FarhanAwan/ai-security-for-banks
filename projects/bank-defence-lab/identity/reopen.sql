-- Break it on purpose: somebody means well and lets the normal backup copy the disk of DC1 as well.
--   sqlcmd -S localhost -E -d AIL_DEV_BANKDEF -W -i reopen.sql
SET NOCOUNT ON;
INSERT ident.can (from_id, how, to_id, since, reason)
SELECT f.id, 'copies the disk of', t.id, '2026-12-25', 'one backup for everything'
FROM ident.thing f JOIN ident.thing t ON t.name = 'DC1'
WHERE f.name = 'svc-backup' AND NOT EXISTS (SELECT 1 FROM ident.can c WHERE c.from_id = f.id AND c.to_id = t.id);
SELECT COUNT(*) AS people_with_a_way FROM ident.ways_to('Directory admins', NULL) WHERE nr = 1 AND kind = 'person';
SELECT road FROM ident.ways_to('Directory admins', NULL) WHERE nr = 1 AND name = 's122';
