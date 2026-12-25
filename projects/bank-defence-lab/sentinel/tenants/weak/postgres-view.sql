-- A view as most people write it. It reads the table with the rights of the person who made it (here: the server's admin).
DROP VIEW ten.open_cases;
CREATE VIEW ten.open_cases AS SELECT org_id, case_id, title FROM ten.cases WHERE state = 'open';
GRANT SELECT ON ten.open_cases TO ten_app;
