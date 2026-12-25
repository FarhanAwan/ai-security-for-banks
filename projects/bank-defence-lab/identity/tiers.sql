-- Every right that leads UP: somebody on a lower floor holds something on a higher one (0 is the top floor).
--   sqlcmd -S localhost -E -d AIL_DEV_BANKDEF -W -i tiers.sql
SET NOCOUNT ON;
SELECT f.tier AS from_tier, f.name AS who, c.how, t.tier AS to_tier, t.name AS what, c.reason
FROM ident.can c
JOIN ident.thing f ON f.id = c.from_id
JOIN ident.thing t ON t.id = c.to_id
WHERE f.tier > t.tier
ORDER BY t.tier, c.id;
