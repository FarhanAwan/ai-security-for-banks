-- The shortest way to the directory admins, as a recursive query. Safe to run again.
--   sqlcmd -S localhost -E -d AIL_DEV_BANKDEF -W -i paths.sql
CREATE OR ALTER FUNCTION ident.ways_to (@goal varchar(40), @without int) RETURNS TABLE AS
RETURN
    WITH way AS (
        -- step 0: we stand on the goal
        SELECT t.id, 0 AS steps, CAST(t.name AS varchar(1000)) AS road, CAST('/' + CAST(t.id AS varchar(10)) + '/' AS varchar(1000)) AS seen
        FROM ident.thing t WHERE t.name = @goal
        UNION ALL
        -- one step back: who can do something with the place where we stand?
        SELECT f.id, w.steps + 1, CAST(f.name + ' -[' + c.how + ']-> ' + w.road AS varchar(1000)),
               CAST(w.seen + CAST(f.id AS varchar(10)) + '/' AS varchar(1000))
        FROM way w
        JOIN ident.can c ON c.to_id = w.id
        JOIN ident.thing f ON f.id = c.from_id
        WHERE w.seen NOT LIKE '%/' + CAST(f.id AS varchar(10)) + '/%'      -- never visit a place twice: groups can contain each other
          AND c.id <> ISNULL(@without, -1)                                 -- "what if this right were gone?"
    )
    SELECT t.kind, t.name, w.steps, w.road, ROW_NUMBER() OVER (PARTITION BY w.id ORDER BY w.steps, w.road) AS nr
    FROM way w JOIN ident.thing t ON t.id = w.id
    WHERE w.steps > 0;
GO
