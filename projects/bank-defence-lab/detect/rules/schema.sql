-- Lesson 14: the recording, an invented normal day and the attacker's diary. Can be run again.
IF SCHEMA_ID('detect') IS NULL EXEC ('CREATE SCHEMA detect');
GO
DROP TABLE IF EXISTS detect.exercise;
CREATE TABLE detect.exercise (
    data_set     varchar(10)   NOT NULL,     -- 'recording' (real exercise) or 'invented' (our normal day)
    line_no      int           NOT NULL,
    utc          datetime2(3)  NOT NULL,     -- when it happened
    received_utc datetime2(3)  NULL,         -- when it reached the collector
    computer     nvarchar(60)  NULL,         -- whose log it is
    source       nvarchar(100) NULL,
    event_id     int           NOT NULL,
    target_user  nvarchar(100) NULL,
    subject_user nvarchar(100) NULL,
    workstation  nvarchar(60)  NULL,
    ip           varchar(60)   NULL,
    sub_status   varchar(12)   NULL,
    service_name nvarchar(100) NULL,
    encryption   varchar(12)   NULL,
    process      nvarchar(260) NULL,
    share_name   nvarchar(100) NULL,
    CONSTRAINT pk_exercise PRIMARY KEY (data_set, line_no)
);
CREATE INDEX ix_exercise_event ON detect.exercise (data_set, event_id, utc) INCLUDE (target_user, workstation, ip);
DROP TABLE IF EXISTS detect.diary;
CREATE TABLE detect.diary (nr int PRIMARY KEY, utc datetime2(0), technique varchar(12), target nvarchar(60), what nvarchar(60));
GO
-- Password spraying: many different accounts fail, seen from one place, within a time window that moves with the events.
-- @by = 'ip' or 'computer'. One row each time the count climbs to @limit.
CREATE OR ALTER FUNCTION detect.spray (@data_set varchar(10), @by varchar(10), @limit int, @seconds int)
RETURNS TABLE AS RETURN
WITH f AS (
    SELECT line_no, utc, target_user, CASE @by WHEN 'ip' THEN CAST(ip AS nvarchar(60)) ELSE workstation END AS place
    FROM detect.exercise WHERE data_set = @data_set AND event_id = 4625
), c AS (
    SELECT a.place, a.utc, a.line_no, w.accounts
    FROM f AS a CROSS APPLY (SELECT COUNT(DISTINCT b.target_user) AS accounts FROM f AS b
                             WHERE b.place = a.place AND b.utc > DATEADD(second, -@seconds, a.utc)
                               AND (b.utc < a.utc OR (b.utc = a.utc AND b.line_no <= a.line_no))) AS w
), g AS (
    SELECT *, LAG(accounts, 1, 0) OVER (PARTITION BY place ORDER BY utc, line_no) AS before FROM c
)
SELECT place, utc AS rang_at, accounts FROM g WHERE accounts >= @limit AND before < @limit;
GO
-- Known shared servers get an own limit. Each line needs a reason, an owner and an end date. After that date the normal rule counts again.
DROP TABLE IF EXISTS detect.shared_server;
CREATE TABLE detect.shared_server (computer nvarchar(60) PRIMARY KEY, own_limit int NOT NULL, reason nvarchar(200) NOT NULL,
                                   owner nvarchar(60) NOT NULL, valid_until date NOT NULL);
INSERT detect.shared_server VALUES ('CALLCENTRE-SRV', 20, '400 people begin at nine', 'Rehan', '20271231');
GO
CREATE OR ALTER FUNCTION detect.spray_tuned (@data_set varchar(10))
RETURNS TABLE AS RETURN
SELECT w.place, w.rang_at, w.accounts FROM detect.spray(@data_set, 'computer', 5, 60) AS w
WHERE NOT EXISTS (SELECT 1 FROM detect.shared_server AS s WHERE s.computer = w.place AND s.valid_until >= CAST(SYSUTCDATETIME() AS date))
UNION ALL
SELECT w.place, w.rang_at, w.accounts
FROM detect.shared_server AS s CROSS APPLY detect.spray(@data_set, 'computer', s.own_limit, 60) AS w
WHERE w.place = s.computer AND s.valid_until >= CAST(SYSUTCDATETIME() AS date);
GO
