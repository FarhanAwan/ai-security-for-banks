-- The practice portal of Sitara Bank: schema "portal" in AIL_DEV_BANKDEF. Safe to run again. Every person is invented.
-- Normally started by:  py -X utf8 bank_db.py
IF SCHEMA_ID('portal') IS NULL EXEC ('CREATE SCHEMA portal');
GO
DROP PROCEDURE IF EXISTS portal.find_payee_glued, portal.find_payee_safe;
DROP TABLE IF EXISTS portal.audit, portal.message, portal.payee, portal.statement, portal.customer;
GO
CREATE TABLE portal.customer (
    id      int            NOT NULL PRIMARY KEY,
    name    nvarchar(60)   NOT NULL,
    salt    binary(16)     NOT NULL,
    pw_hash binary(32)     NOT NULL);
CREATE TABLE portal.statement (
    id          int           NOT NULL PRIMARY KEY,
    customer_id int           NOT NULL REFERENCES portal.customer,
    period      char(7)       NOT NULL,
    balance     decimal(12,2) NOT NULL);
CREATE TABLE portal.payee (
    id          int IDENTITY  NOT NULL PRIMARY KEY,
    customer_id int           NOT NULL REFERENCES portal.customer,
    name        nvarchar(60)  NOT NULL,
    city        nvarchar(40)  NOT NULL);
CREATE TABLE portal.message (
    id          int IDENTITY  NOT NULL PRIMARY KEY,
    customer_id int           NOT NULL REFERENCES portal.customer,
    body        nvarchar(400) NOT NULL);
CREATE TABLE portal.audit (
    id          int IDENTITY  NOT NULL PRIMARY KEY,
    at_utc      datetime2(3)  NOT NULL DEFAULT SYSUTCDATETIME(),
    customer_id int           NULL,
    action      varchar(40)   NOT NULL,
    record_id   int           NULL,
    detail      nvarchar(1000) NULL);
GO
INSERT portal.statement VALUES
    (4711, 88, '2026-10',  84250.00), (4712, 91, '2026-10', 1930400.00),
    (4713, 88, '2026-11',  79110.50), (4714, 91, '2026-11', 2104775.25);
INSERT portal.payee (customer_id, name, city) VALUES
    (88, N'Maria D''Souza', N'Karachi'), (88, N'Imran Qureshi', N'Lahore'),
    (88, N'Ayesha Siddiqui', N'Multan'), (91, N'Tariq Mehmood', N'Quetta');
GO
-- A database user for the portal, with few rights. It has no login: the portal steps down to it (see query() in portal_repaired.py).
IF USER_ID('portal_app') IS NULL CREATE USER portal_app WITHOUT LOGIN;
GRANT SELECT ON portal.customer  TO portal_app;
GRANT SELECT ON portal.statement TO portal_app;
GRANT SELECT ON portal.payee     TO portal_app;
GRANT SELECT, INSERT ON portal.message TO portal_app;
GRANT INSERT ON portal.audit     TO portal_app;
GO
-- The same search twice, as a procedure. Only one of them keeps the name out of the command.
CREATE PROCEDURE portal.find_payee_glued @customer int, @name nvarchar(60) AS
BEGIN
    DECLARE @sql nvarchar(400) = N'SELECT name, city FROM portal.payee WHERE customer_id = '
        + CAST(@customer AS nvarchar(10)) + N' AND name LIKE ''%' + @name + N'%''';
    EXEC (@sql);
END
GO
CREATE PROCEDURE portal.find_payee_safe @customer int, @name nvarchar(60) AS
BEGIN
    DECLARE @sql nvarchar(400) = N'SELECT name, city FROM portal.payee WHERE customer_id = @c AND name LIKE ''%'' + @n + ''%''';
    EXEC sp_executesql @sql, N'@c int, @n nvarchar(60)', @c = @customer, @n = @name;
END
GO
