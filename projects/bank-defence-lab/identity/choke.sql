-- Which ONE right should we take away? For each right: how many people still reach the directory admins without it?
--   sqlcmd -S localhost -E -d AIL_DEV_BANKDEF -W -i choke.sql
SET NOCOUNT ON;
SELECT TOP (6) f.name AS who, c.how, t.name AS what, c.since,
       (SELECT COUNT(DISTINCT w.name) FROM ident.ways_to('Directory admins', c.id) w WHERE w.kind = 'person') AS people_left
FROM ident.can c
JOIN ident.thing f ON f.id = c.from_id
JOIN ident.thing t ON t.id = c.to_id
WHERE f.kind <> 'person'                -- taking one person out of a group helps only against that person
ORDER BY people_left, c.id;
