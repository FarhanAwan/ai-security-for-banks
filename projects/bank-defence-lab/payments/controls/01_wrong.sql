-- Lesson 17, the wrong way: maker and checker live only in the program. The database knows nothing about them.
-- Can be run again: it drops only its own objects (ctl.w_...).
SET QUOTED_IDENTIFIER ON; SET ANSI_NULLS ON; SET NOCOUNT ON;
GO
IF SCHEMA_ID('ctl') IS NULL EXEC ('CREATE SCHEMA ctl');
GO
DROP TABLE IF EXISTS ctl.w_log, ctl.w_request, ctl.w_limit;
GO
CREATE TABLE ctl.w_limit (account varchar(20) PRIMARY KEY, limit_pkr decimal(18,2) NOT NULL);
CREATE TABLE ctl.w_request (
  request_id  int IDENTITY PRIMARY KEY,
  account     varchar(20)   NOT NULL,
  new_limit   decimal(18,2) NOT NULL,
  made_by     varchar(30)   NOT NULL,
  approved_by varchar(30)   NULL
);
CREATE TABLE ctl.w_log (id int IDENTITY PRIMARY KEY, who varchar(30) NOT NULL, what varchar(100) NOT NULL);
INSERT ctl.w_limit VALUES ('SITA-0042', 200000), ('SITA-0077', 200000);
GO
-- One user for the whole branch program. Every clerk's screen works with it.
DROP USER IF EXISTS ctl_w_branch;
CREATE USER ctl_w_branch WITHOUT LOGIN;
GRANT SELECT, INSERT, UPDATE, DELETE ON ctl.w_limit   TO ctl_w_branch;
GRANT SELECT, INSERT, UPDATE, DELETE ON ctl.w_request TO ctl_w_branch;
GRANT SELECT, INSERT, UPDATE, DELETE ON ctl.w_log     TO ctl_w_branch;
GO
