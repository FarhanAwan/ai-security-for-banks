-- Two banks in one table, SQL Server. Schema "ten" in AIL_DEV_BANKDEF. Can be run again: it removes its own things first.
-- doors.py and desk.py run this file for you.
IF EXISTS (SELECT 1 FROM sys.security_policies WHERE name = 'own_bank') DROP SECURITY POLICY ten.own_bank;
DROP VIEW IF EXISTS ten.open_cases;
DROP TABLE IF EXISTS ten.comments;
DROP TABLE IF EXISTS ten.cases;
DROP FUNCTION IF EXISTS ten.same_bank;
DROP SCHEMA IF EXISTS ten;
DROP USER IF EXISTS ten_desk;
DROP USER IF EXISTS ten_owner;
GO
CREATE USER ten_owner WITHOUT LOGIN;      -- owns the tables, like the account that installs new versions
CREATE USER ten_desk  WITHOUT LOGIN;      -- the program of the desk works as this one
GO
CREATE SCHEMA ten AUTHORIZATION ten_owner;
GO
CREATE TABLE ten.cases (
  org_id   varchar(20)      NOT NULL CHECK (org_id IN ('sitara', 'noor')),
  case_id  char(64)         NOT NULL,
  title    nvarchar(200)    NOT NULL,
  state    varchar(10)      NOT NULL DEFAULT 'open',
  CONSTRAINT pk_cases PRIMARY KEY (org_id, case_id)
);
CREATE TABLE ten.comments (
  org_id   varchar(20)      NOT NULL,
  case_id  char(64)         NOT NULL,
  who      varchar(20)      NOT NULL,
  words    nvarchar(400)    NOT NULL,
  CONSTRAINT fk_comment_case FOREIGN KEY (org_id, case_id) REFERENCES ten.cases (org_id, case_id)
);
GO
-- THE RULE, part 1: when does a row belong to the bank that signed in?
CREATE FUNCTION ten.same_bank (@org_id varchar(20)) RETURNS TABLE WITH SCHEMABINDING AS
RETURN SELECT 1 AS ok WHERE @org_id = CAST(SESSION_CONTEXT(N'org_id') AS varchar(20));
GO
-- THE RULE, part 2: hang it on the tables. FILTER hides rows. BLOCK refuses rows that somebody writes for another bank.
CREATE SECURITY POLICY ten.own_bank
  ADD FILTER PREDICATE ten.same_bank(org_id) ON ten.cases,
  ADD BLOCK  PREDICATE ten.same_bank(org_id) ON ten.cases    AFTER INSERT,
  ADD BLOCK  PREDICATE ten.same_bank(org_id) ON ten.cases    AFTER UPDATE,
  ADD FILTER PREDICATE ten.same_bank(org_id) ON ten.comments,
  ADD BLOCK  PREDICATE ten.same_bank(org_id) ON ten.comments AFTER INSERT,
  ADD BLOCK  PREDICATE ten.same_bank(org_id) ON ten.comments AFTER UPDATE
  WITH (STATE = OFF);                     -- off while we fill the tables, on at the end of this file
GO
CREATE VIEW ten.open_cases AS SELECT org_id, case_id, title FROM ten.cases WHERE state = 'open';
GO
GRANT SELECT, INSERT, UPDATE ON ten.cases      TO ten_desk;
GRANT SELECT, INSERT         ON ten.comments   TO ten_desk;
GRANT SELECT                 ON ten.open_cases TO ten_desk;
GO
INSERT INTO ten.cases (org_id, case_id, title) VALUES
  ('sitara', 'f2f0a18a3618791fd5f13e607dfc56ba6c77dbcab397f3f63f3963778349a5ec', N'Sitara: mail server not patched, repair planned for Saturday'),
  ('sitara', 'e881a03d547d9fe9f4c2c7532cbbaca78a060375ad89aa88e9cdebc7ff21a78c', N'Sitara: desktop in Multan sends data at night'),
  ('sitara', 'e27ca11f630390013f009963ef74e7a9151db5978b2d1d01335f7653c16c6791', N'Sitara: 40 failed sign-ins on an admin account'),
  ('sitara', '5f47551be38fd338b24f9b800a1bfc3e6671fd5306abcb8cb5c0a561960031e7', N'Sitara: unknown USB stick in branch 112'),
  ('noor', '736f7f66bd55ea4f144e22c111a0fe4849eaa934cbc4b17474fa1ea865198995', N'Noor: scan from a guest computer'),
  ('noor', 'fffccfbf67a7920d968d5e4f08ab8010700132037f8932d3816ed2eebe69c3fe', N'Noor: two cards used in two cities'),
  ('noor', '51724948316cd742cc73a9e5dc5bc2bba9688a109eb20446737238e8b12d0491', N'Noor: backup failed twice');
GO
ALTER SECURITY POLICY ten.own_bank WITH (STATE = ON);
GO
