-- Database AIL_DEV_BANKDEF, schema detect. Can be run again. load.py runs it for you.
IF SCHEMA_ID('detect') IS NULL EXEC ('CREATE SCHEMA detect');
GO
IF OBJECT_ID('detect.event_log') IS NULL
CREATE TABLE detect.event_log (
    log_name   varchar(20)   NOT NULL,
    record_id  bigint        NOT NULL,      -- Windows counts the events of each log
    utc        datetime2(3)  NOT NULL,      -- always UTC, never local time
    source     nvarchar(200) NOT NULL,
    event_id   int           NOT NULL,
    level_no   tinyint       NOT NULL,      -- 1 critical, 2 error, 3 warning, 4 information, 0 "not said"
    -- The time belongs to the key: a new log file can begin with record 1 again.
    CONSTRAINT pk_event_log PRIMARY KEY (log_name, record_id, utc)
);
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'ix_event_source_time')
    CREATE INDEX ix_event_source_time ON detect.event_log (event_id, source, utc);
GO
-- Failed sign-ins to SQL Server (event 18456): one row each time the count climbs to @limit within @seconds.
CREATE OR ALTER FUNCTION detect.signin_bursts (@limit int, @seconds int)
RETURNS TABLE AS RETURN
WITH f AS (
    SELECT a.source, a.utc, a.record_id, w.n
    FROM detect.event_log AS a
    CROSS APPLY (SELECT COUNT(*) AS n
                 FROM detect.event_log AS b
                 WHERE b.source = a.source AND b.event_id = 18456
                   AND b.utc <= a.utc AND b.utc > DATEADD(second, -@seconds, a.utc)) AS w
    WHERE a.event_id = 18456 AND a.source LIKE 'MSSQL%'
), g AS (
    SELECT *, LAG(n, 1, 0) OVER (PARTITION BY source ORDER BY utc, record_id) AS before
    FROM f
)
SELECT source, utc AS rang_at, n AS failures FROM g WHERE n >= @limit AND before < @limit;
GO
