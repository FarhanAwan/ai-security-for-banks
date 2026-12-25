-- Door 20, which our list of nineteen did not have. Dania's connection, the rule is ON, and nobody asks the table itself.
--   sqlcmd -S localhost -E -d AIL_DEV_BANKDEF -W -i door20.sql
-- SQL Server keeps statistics about a column, to plan its queries. In them stand real values, from the rows of ALL banks.
SET NOCOUNT ON;
EXEC sp_set_session_context N'org_id', 'noor', @read_only = 1;
EXECUTE AS USER = 'ten_desk';
DECLARE @n int = (SELECT count(*) FROM ten.cases WHERE title LIKE '%mail server%');      -- one search, and SQL Server makes the statistics
PRINT '== 1. the desk may read the table';
SELECT count(*) AS cases_that_dania_sees FROM ten.cases;
SELECT CAST(h.range_high_key AS nvarchar(80)) AS from_the_statistics
FROM sys.stats s CROSS APPLY sys.dm_db_stats_histogram(s.object_id, s.stats_id) h
WHERE s.object_id = OBJECT_ID('ten.cases') AND CAST(h.range_high_key AS nvarchar(80)) LIKE 'Sitara:%';
REVERT;
GO
PRINT '== 2. the repair: the desk reads through the view, and has no right to read the table';
REVOKE SELECT ON ten.cases FROM ten_desk;
EXECUTE AS USER = 'ten_desk';
SELECT count(*) AS cases_that_dania_sees FROM ten.open_cases;
SELECT CAST(h.range_high_key AS nvarchar(80)) AS from_the_statistics
FROM sys.stats s CROSS APPLY sys.dm_db_stats_histogram(s.object_id, s.stats_id) h
WHERE s.object_id = OBJECT_ID('ten.cases') AND CAST(h.range_high_key AS nvarchar(80)) LIKE 'Sitara:%';
PRINT '== 3. what stays: the number of rows of all banks';
SELECT max(rows) AS rows_of_all_banks FROM sys.partitions WHERE object_id = OBJECT_ID('ten.cases');
REVERT;
GO
GRANT SELECT ON ten.cases TO ten_desk;          -- back to the state of the lesson, because desk.py reads the table
GO
