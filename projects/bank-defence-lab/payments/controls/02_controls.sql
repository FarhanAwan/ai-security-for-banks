-- Lesson 17, the right way: the database itself knows who may do what, counts persons and keeps a chained log.
-- Can be run again: it drops only its own objects in the schema ctl and its users (ctl_...).
SET QUOTED_IDENTIFIER ON; SET ANSI_NULLS ON; SET NOCOUNT ON;
GO
IF SCHEMA_ID('ctl') IS NULL EXEC ('CREATE SCHEMA ctl');
GO
DROP PROCEDURE IF EXISTS ctl.ask, ctl.approve, ctl.apply_request, ctl.write_log;
DROP TABLE IF EXISTS ctl.customer_limit, ctl.request, ctl.admin_log;
DROP FUNCTION IF EXISTS ctl.log_text, ctl.part, ctl.me;
DROP TABLE IF EXISTS ctl.staff_login, ctl.staff;
DROP USER IF EXISTS ctl_bilal; DROP USER IF EXISTS ctl_hina; DROP USER IF EXISTS ctl_omar_desk;
DROP USER IF EXISTS ctl_omar_admin; DROP USER IF EXISTS ctl_job; DROP USER IF EXISTS ctl_audit; DROP USER IF EXISTS ctl_dba;
DROP ROLE IF EXISTS ctl_maker; DROP ROLE IF EXISTS ctl_checker;
GO
-- 1. PEOPLE. A person can have several logins. The rules look at the person.
CREATE TABLE ctl.staff (person_id int PRIMARY KEY, name nvarchar(40) NOT NULL);
CREATE TABLE ctl.staff_login (db_user sysname PRIMARY KEY, person_id int NOT NULL REFERENCES ctl.staff);
INSERT ctl.staff VALUES (1, N'Bilal'), (2, N'Hina'), (3, N'Omar'), (9, N'Night job');
INSERT ctl.staff_login VALUES ('ctl_bilal', 1), ('ctl_hina', 2), ('ctl_omar_desk', 3), ('ctl_omar_admin', 3), ('ctl_job', 9);
GO
-- Who is asking? The answer comes from the connection, never from a parameter.
CREATE FUNCTION ctl.me() RETURNS int AS
BEGIN
  RETURN (SELECT person_id FROM ctl.staff_login WHERE db_user = USER_NAME());
END;
GO
-- 2. REQUESTS AND LIMITS. The table refuses what nobody may do, whatever program asks.
CREATE TABLE ctl.request (
  request_id  int IDENTITY PRIMARY KEY,
  account     varchar(20)   NOT NULL,
  new_limit   decimal(18,2) NOT NULL CHECK (new_limit > 0),
  reason      nvarchar(200) NOT NULL CHECK (LEN(reason) >= 10),
  made_by     int           NOT NULL REFERENCES ctl.staff,
  made_at     datetime2(3)  NOT NULL DEFAULT SYSUTCDATETIME(),
  approved_by int           NULL     REFERENCES ctl.staff,
  approved_at datetime2(3)  NULL,
  applied_at  datetime2(3)  NULL,
  CONSTRAINT two_people     CHECK (approved_by <> made_by),        -- empty approved_by: "unknown", and that passes
  CONSTRAINT whole_approval CHECK (IIF(approved_by IS NULL, 0, 1) = IIF(approved_at IS NULL, 0, 1)),
  CONSTRAINT apply_approved CHECK (applied_at IS NULL OR approved_by IS NOT NULL)
);
CREATE TABLE ctl.customer_limit (
  account    varchar(20) PRIMARY KEY,
  limit_pkr  decimal(18,2) NOT NULL,
  request_id int           NOT NULL REFERENCES ctl.request,        -- each limit names the request it comes from
  changed_at datetime2(3)  NOT NULL
);
GO
-- 3. THE LOG. Each row holds a hash over its own content and the hash of the row before.
CREATE TABLE ctl.admin_log (
  seq       bigint        PRIMARY KEY,
  at        datetime2(3)  NOT NULL,
  person_id int           NULL,
  db_user   sysname       NOT NULL,
  came_from sysname       NOT NULL,          -- the login that really opened the connection
  action    varchar(20)   NOT NULL,
  target    varchar(40)   NOT NULL,
  detail    nvarchar(300) NOT NULL,
  result    varchar(20)   NOT NULL,
  prev_hash binary(32)    NOT NULL,
  row_hash  binary(32)    NOT NULL
);
GO
-- One field with its length in front, so that 'ab' + 'c' can't look like 'a' + 'bc'.
CREATE FUNCTION ctl.part(@s nvarchar(400)) RETURNS nvarchar(420) AS
BEGIN
  RETURN ISNULL(CAST(DATALENGTH(@s) / 2 AS nvarchar(10)) + N':' + @s, N'-') + N',';
END;
GO
CREATE FUNCTION ctl.log_text(@seq bigint, @at datetime2(3), @person int, @db_user sysname, @came_from sysname, @action varchar(20),
                             @target varchar(40), @detail nvarchar(300), @result varchar(20)) RETURNS nvarchar(max) AS
BEGIN
  RETURN ctl.part(CAST(@seq AS nvarchar(20))) + ctl.part(CONVERT(nvarchar(30), @at, 121)) + ctl.part(CAST(@person AS nvarchar(20)))
       + ctl.part(@db_user) + ctl.part(@came_from) + ctl.part(@action) + ctl.part(@target) + ctl.part(@detail) + ctl.part(@result);
END;
GO
-- Nobody gets a right on this procedure. Only the other procedures call it.
CREATE PROCEDURE ctl.write_log @action varchar(20), @target varchar(40), @detail nvarchar(300), @result varchar(20) AS
BEGIN
  SET NOCOUNT ON; SET XACT_ABORT ON;
  DECLARE @seq bigint, @prev binary(32), @at datetime2(3) = SYSUTCDATETIME(), @me int = ctl.me();
  BEGIN TRAN;
    SELECT TOP (1) @seq = seq, @prev = row_hash FROM ctl.admin_log WITH (UPDLOCK, HOLDLOCK) ORDER BY seq DESC;
    SET @seq = ISNULL(@seq, 0) + 1;
    SET @prev = ISNULL(@prev, 0x00);
    INSERT ctl.admin_log (seq, at, person_id, db_user, came_from, action, target, detail, result, prev_hash, row_hash)
    VALUES (@seq, @at, @me, USER_NAME(), ORIGINAL_LOGIN(), @action, @target, @detail, @result, @prev,
            HASHBYTES('SHA2_256', @prev + CAST(ctl.log_text(@seq, @at, @me, USER_NAME(), ORIGINAL_LOGIN(), @action, @target, @detail, @result)
                                               AS varbinary(max))));
  COMMIT;
END;
GO
CREATE TRIGGER ctl.log_only_grows ON ctl.admin_log INSTEAD OF UPDATE, DELETE AS
BEGIN
  THROW 50031, 'The log only grows.', 1;
END;
GO
-- 4. A CHANGED REQUEST IS A NEW REQUEST. It loses its approval, and whoever changed it is now the maker.
CREATE TRIGGER ctl.changed_request ON ctl.request AFTER UPDATE AS
BEGIN
  SET NOCOUNT ON;
  IF NOT (UPDATE(account) OR UPDATE(new_limit) OR UPDATE(reason)) RETURN;
  IF EXISTS (SELECT 1 FROM deleted WHERE applied_at IS NOT NULL)
  BEGIN
    ROLLBACK;
    THROW 50032, 'This request is finished. Make a new one.', 1;
  END;
  DECLARE @changed TABLE (request_id int, new_limit decimal(18,2), had_approval bit);
  INSERT @changed
    SELECT i.request_id, i.new_limit, IIF(d.approved_by IS NULL, 0, 1)
    FROM   inserted i JOIN deleted d ON d.request_id = i.request_id
    WHERE  EXISTS (SELECT i.account, i.new_limit, i.reason EXCEPT SELECT d.account, d.new_limit, d.reason);
  UPDATE r
  SET    made_by = ctl.me(), made_at = SYSUTCDATETIME(), approved_by = NULL, approved_at = NULL
  FROM   ctl.request r JOIN @changed c ON c.request_id = r.request_id;
  -- one line in the log for each changed request
  DECLARE @id int, @target varchar(40), @detail nvarchar(300), @result varchar(20);
  WHILE EXISTS (SELECT 1 FROM @changed)
  BEGIN
    SELECT TOP (1) @id = request_id, @target = CONCAT('request ', request_id), @detail = CONCAT(N'new limit ', new_limit),
                   @result = IIF(had_approval = 1, 'approval removed', 'changed') FROM @changed ORDER BY request_id;
    EXEC ctl.write_log 'change', @target, @detail, @result;
    DELETE @changed WHERE request_id = @id;
  END;
END;
GO
-- 5. THE DOORS
CREATE PROCEDURE ctl.ask @account varchar(20), @new_limit decimal(18,2), @reason nvarchar(200) AS
BEGIN
  SET NOCOUNT ON; SET XACT_ABORT ON;
  DECLARE @me int = ctl.me(), @id int, @target varchar(40), @detail nvarchar(300);
  BEGIN TRAN;
    INSERT ctl.request (account, new_limit, reason, made_by) VALUES (@account, @new_limit, @reason, @me);
    SET @id = SCOPE_IDENTITY();
    SELECT @target = CONCAT('request ', @id), @detail = CONCAT(@account, N' to ', @new_limit, N': ', @reason);
    EXEC ctl.write_log 'ask', @target, @detail, 'waiting';
  COMMIT;
  SELECT @id AS request_id;
END;
GO
-- The checker says which account and which limit they saw. If the row says something else by now, there is no approval.
CREATE PROCEDURE ctl.approve @request_id int, @account_seen varchar(20), @limit_seen decimal(18,2) AS
BEGIN
  SET NOCOUNT ON; SET XACT_ABORT ON;
  -- A refused try must stay in the log. Inside somebody else's transaction their ROLLBACK would take the line out again.
  IF @@TRANCOUNT > 0 THROW 50033, 'approve must not run inside another transaction.', 1;
  SET IMPLICIT_TRANSACTIONS OFF;
  DECLARE @me int = ctl.me(), @result varchar(20), @target varchar(40) = CONCAT('request ', @request_id), @locked int,
          @detail nvarchar(300) = CONCAT(N'saw ', @account_seen, N' to ', @limit_seen), @wrote_it bit;
  BEGIN TRAN;
    -- first the lock: nobody may write on the request between our look into the log and our UPDATE
    SET @locked = (SELECT request_id FROM ctl.request WITH (UPDLOCK) WHERE request_id = @request_id);
    -- everybody who asked for it or changed it is a maker, not only the last one
    SET @wrote_it = IIF(EXISTS (SELECT 1 FROM ctl.admin_log WHERE target = @target AND action IN ('ask', 'change') AND person_id = @me), 1, 0);
    UPDATE ctl.request
    SET    approved_by = @me, approved_at = SYSUTCDATETIME()
    WHERE  request_id = @request_id AND approved_by IS NULL AND applied_at IS NULL
      AND  @wrote_it = 0
      AND  account = @account_seen AND new_limit = @limit_seen;
    IF @@ROWCOUNT = 1 SET @result = 'approved';
    ELSE SET @result = ISNULL((SELECT CASE WHEN approved_by IS NOT NULL THEN 'refused: closed'
                                           WHEN @wrote_it = 1            THEN 'refused: same person'
                                           ELSE 'refused: changed' END
                               FROM ctl.request WHERE request_id = @request_id), 'refused: unknown');
    EXEC ctl.write_log 'approve', @target, @detail, @result;        -- a refused try is written down too
  COMMIT;
  SELECT @result AS result;
END;
GO
-- The night job puts approved requests into force. Each one works once.
CREATE PROCEDURE ctl.apply_request @request_id int AS
BEGIN
  SET NOCOUNT ON; SET XACT_ABORT ON;
  DECLARE @result varchar(20), @target varchar(40) = CONCAT('request ', @request_id);
  BEGIN TRAN;
    UPDATE ctl.request SET applied_at = SYSUTCDATETIME()
    WHERE  request_id = @request_id AND approved_by IS NOT NULL AND applied_at IS NULL;
    IF @@ROWCOUNT = 0 SET @result = 'nothing to apply';
    ELSE
    BEGIN
      UPDATE l SET limit_pkr = r.new_limit, request_id = r.request_id, changed_at = r.applied_at
      FROM   ctl.customer_limit l JOIN ctl.request r ON r.account = l.account WHERE r.request_id = @request_id;
      IF @@ROWCOUNT = 0
        INSERT ctl.customer_limit (account, limit_pkr, request_id, changed_at)
          SELECT account, new_limit, request_id, applied_at FROM ctl.request WHERE request_id = @request_id;
      SET @result = 'applied';
    END;
    EXEC ctl.write_log 'apply', @target, N'', @result;
  COMMIT;
  SELECT @result AS result;
END;
GO
-- 6. RIGHTS. Users WITHOUT LOGIN: they exist only in this database, and we play them with EXECUTE AS.
CREATE USER ctl_bilal WITHOUT LOGIN; CREATE USER ctl_hina WITHOUT LOGIN;
CREATE USER ctl_omar_desk WITHOUT LOGIN; CREATE USER ctl_omar_admin WITHOUT LOGIN;
CREATE USER ctl_job WITHOUT LOGIN; CREATE USER ctl_audit WITHOUT LOGIN; CREATE USER ctl_dba WITHOUT LOGIN;
GO
CREATE ROLE ctl_maker; CREATE ROLE ctl_checker;
ALTER ROLE ctl_maker   ADD MEMBER ctl_bilal;
ALTER ROLE ctl_maker   ADD MEMBER ctl_omar_desk;
ALTER ROLE ctl_checker ADD MEMBER ctl_hina;
ALTER ROLE ctl_checker ADD MEMBER ctl_omar_admin;

GRANT SELECT ON ctl.request TO ctl_maker, ctl_checker;
GRANT EXECUTE ON ctl.ask TO ctl_maker;
GRANT UPDATE ON ctl.request (new_limit, reason) TO ctl_maker;       -- column rights: they may correct a typing mistake, no more
GRANT EXECUTE ON ctl.approve TO ctl_checker;                        -- no UPDATE right at all
GRANT EXECUTE ON ctl.apply_request TO ctl_job;
GRANT SELECT ON SCHEMA::ctl TO ctl_audit;                           -- sees everything, changes nothing
GRANT CONTROL ON SCHEMA::ctl TO ctl_dba;                            -- the administrator of this schema
GO
-- 7. START. The limits of today need a request too, or the search for side doors would never be empty.
DECLARE @t TABLE (id int);
EXECUTE AS USER = 'ctl_bilal';
INSERT @t EXEC ctl.ask 'SITA-0042', 200000, N'Limit at the start of the system';
INSERT @t EXEC ctl.ask 'SITA-0077', 200000, N'Limit at the start of the system';
REVERT;
GO
EXECUTE AS USER = 'ctl_hina';
EXEC ctl.approve 1, 'SITA-0042', 200000;
EXEC ctl.approve 2, 'SITA-0077', 200000;
REVERT;
EXECUTE AS USER = 'ctl_job';
EXEC ctl.apply_request 1;
EXEC ctl.apply_request 2;
REVERT;
GO
