-- The same walk WITHOUT the line "never visit a place twice". Two groups contain each other, so it never ends by itself.
--   sqlcmd -S localhost -E -d AIL_DEV_BANKDEF -W -i loop.sql
SET NOCOUNT ON;
WITH way AS (
    SELECT id, 0 AS steps FROM ident.thing WHERE name = 'Branch Lahore'
    UNION ALL
    SELECT c.from_id, w.steps + 1 FROM way w JOIN ident.can c ON c.to_id = w.id WHERE c.from_id IN (SELECT id FROM ident.thing WHERE kind = 'group')
)
SELECT MAX(steps) AS steps FROM way;
