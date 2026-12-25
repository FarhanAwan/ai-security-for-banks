-- Schema "ident" in AIL_DEV_BANKDEF: an invented sign-in log and an invented directory. Safe to run again.
-- Normally started by:  py -X utf8 ident_db.py
IF SCHEMA_ID('ident') IS NULL EXEC ('CREATE SCHEMA ident');
GO
DROP VIEW IF EXISTS ident.alarm_account, ident.alarm_source, ident.alarm_source_better, ident.alarm_slow, ident.failure;
DROP FUNCTION IF EXISTS ident.ways_to;
DROP TABLE IF EXISTS ident.signin_truth, ident.signin, ident.can, ident.thing;
GO
CREATE TABLE ident.signin (
    id      int          NOT NULL PRIMARY KEY,
    at_utc  datetime2(0) NOT NULL,
    source  varchar(15)  NOT NULL,
    account varchar(20)  NOT NULL,
    ok      bit          NOT NULL,
    INDEX by_source (source, at_utc) INCLUDE (account, ok),
    INDEX by_account (account, at_utc) INCLUDE (source, ok),
    INDEX by_time (at_utc) INCLUDE (source, account, ok));
-- What we really planted. The rules may not look here. Only the score does.
CREATE TABLE ident.signin_truth (id int NOT NULL PRIMARY KEY, story varchar(20) NOT NULL);
-- The directory: things (people, groups, computers, scripts) and what one can do with another.
CREATE TABLE ident.thing (
    id   int         NOT NULL PRIMARY KEY,
    kind varchar(10) NOT NULL,
    name varchar(40) NOT NULL UNIQUE,
    tier tinyint     NOT NULL);
CREATE TABLE ident.can (
    id      int IDENTITY NOT NULL PRIMARY KEY,
    from_id int          NOT NULL REFERENCES ident.thing,
    how     varchar(30)  NOT NULL,
    to_id   int          NOT NULL REFERENCES ident.thing,
    since   date         NOT NULL,
    reason  varchar(80)  NULL,
    INDEX by_goal (to_id) INCLUDE (from_id, how));
GO
CREATE VIEW ident.failure AS SELECT id, at_utc, source, account FROM ident.signin WHERE ok = 0;
GO
