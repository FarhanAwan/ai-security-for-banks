-- How many people have a way to the directory admins, and what is the way of the account that was guessed?
--   sqlcmd -S localhost -E -d AIL_DEV_BANKDEF -W -i start.sql
SET NOCOUNT ON;
SELECT steps, COUNT(*) AS people FROM ident.ways_to('Directory admins', NULL) WHERE nr = 1 AND kind = 'person' GROUP BY steps ORDER BY steps;
SELECT steps, road FROM ident.ways_to('Directory admins', NULL) WHERE name = 's122' AND nr = 1;
