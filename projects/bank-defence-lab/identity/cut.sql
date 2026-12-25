-- Take ONE right away: the backup account is no longer a directory admin. The way back is printed first.
--   sqlcmd -S localhost -E -d AIL_DEV_BANKDEF -W -i cut.sql
SET NOCOUNT ON;
DECLARE @from int = (SELECT id FROM ident.thing WHERE name = 'svc-backup'), @to int = (SELECT id FROM ident.thing WHERE name = 'Directory admins');
SELECT 'to undo: INSERT ident.can (from_id, how, to_id, since, reason) VALUES (' + CONCAT(from_id, ', ''', how, ''', ', to_id, ', ''', since, ''', ''', reason, ''')') AS way_back
FROM ident.can WHERE from_id = @from AND to_id = @to;
DELETE ident.can WHERE from_id = @from AND to_id = @to;
SELECT @@ROWCOUNT AS rights_taken_away;

SELECT name AS still_reaches_the_admins, road FROM ident.ways_to('Directory admins', NULL) WHERE nr = 1 AND kind = 'person';
SELECT 'yes' AS backup_still_reads_the_files FROM ident.ways_to('Backup readers', NULL) WHERE name = 'svc-backup';
