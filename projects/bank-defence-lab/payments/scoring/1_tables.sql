-- Lesson 16: the tables. Runs again without error. Only the schema "score" is touched.
IF SCHEMA_ID('score') IS NULL EXEC('CREATE SCHEMA score');
GO
DROP TABLE IF EXISTS score.hits, score.points, score.trail, score.truth, score.transfers, score.signins, score.accounts, score.places, score.companies, score.weeks;
GO
CREATE TABLE score.weeks    (week varchar(10) PRIMARY KEY, from_day datetime2(0) NOT NULL, to_day datetime2(0) NOT NULL);
CREATE TABLE score.places   (city varchar(20) PRIMARY KEY, lat float NOT NULL, lon float NOT NULL);
CREATE TABLE score.accounts (account_id varchar(10) PRIMARY KEY, home_city varchar(20) NOT NULL, opened_on date NOT NULL);
CREATE TABLE score.companies(account_id varchar(10) PRIMARY KEY);   -- electricity, schools, shops: checked by the bank, with a contract
CREATE TABLE score.signins  (signin_id int PRIMARY KEY, account_id varchar(10) NOT NULL, at datetime2(0) NOT NULL,
                             device_id varchar(12) NOT NULL, city varchar(20) NULL, ok bit NOT NULL);   -- city NULL = unknown
CREATE TABLE score.transfers(transfer_id int PRIMARY KEY, account_id varchar(10) NOT NULL, to_account varchar(10) NOT NULL,
                             amount int NOT NULL, at datetime2(0) NOT NULL, signin_id int NOT NULL);
-- The answers. No sign may read this table: in real life it does not exist yet at the moment of the payment.
CREATE TABLE score.truth    (transfer_id int PRIMARY KEY, kind varchar(10) NOT NULL, story varchar(30) NOT NULL);   -- honest, stolen, passed on
CREATE TABLE score.hits     (sign varchar(20) NOT NULL, transfer_id int NOT NULL, PRIMARY KEY (sign, transfer_id));
CREATE TABLE score.points   (sign varchar(20) PRIMARY KEY, points int NOT NULL);
CREATE TABLE score.trail    (account_id varchar(10) PRIMARY KEY, step int NOT NULL, role varchar(20) NOT NULL, money_in datetime2(0) NULL);
CREATE INDEX ix_signins   ON score.signins  (account_id, at) INCLUDE (device_id, city, ok);
CREATE INDEX ix_transfers ON score.transfers(account_id, at) INCLUDE (to_account, amount);
CREATE INDEX ix_receivers ON score.transfers(to_account, at) INCLUDE (account_id, amount);
