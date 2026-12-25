-- Lesson 15, the wrong way. It looks fine on the screen and has six holes. Never build it like this.
-- Can be run again: it drops only its own objects (pay.w_...).
SET QUOTED_IDENTIFIER ON; SET ANSI_NULLS ON; SET NOCOUNT ON;
GO
IF SCHEMA_ID('pay') IS NULL EXEC ('CREATE SCHEMA pay');
GO
DROP PROCEDURE IF EXISTS pay.w_check, pay.w_check2;
DROP TABLE IF EXISTS pay.w_released, pay.w_compared, pay.w_code, pay.w_payment;
GO
CREATE TABLE pay.w_payment (
  payment_id  int PRIMARY KEY,
  customer_id int           NOT NULL,
  to_account  varchar(34)   NOT NULL,
  amount      decimal(18,2) NOT NULL
);
CREATE TABLE pay.w_code (                       -- one code per customer
  customer_id int PRIMARY KEY,
  code        char(6)   NOT NULL,               -- the code itself, readable
  tries       int       NOT NULL DEFAULT 0
);
CREATE TABLE pay.w_released (                   -- what goes to the payment system
  id          int IDENTITY PRIMARY KEY,
  payment_id  int           NOT NULL,
  to_account  varchar(34)   NOT NULL,
  amount      decimal(18,2) NOT NULL
);
CREATE TABLE pay.w_compared (id int IDENTITY PRIMARY KEY, typed char(6) NOT NULL);   -- only for the lab: counts comparisons
INSERT pay.w_payment VALUES
  (1, 501, 'PK00SITA0000000000001500',   1500.00),   -- the electricity bill
  (2, 501, 'PK00SITA0000000000667781', 450000.00);   -- a stranger
GO
-- First version: a wrong code is an error, and the error undoes everything.
CREATE PROCEDURE pay.w_check @customer_id int, @payment_id int, @code char(6) AS
BEGIN
  SET NOCOUNT ON; SET XACT_ABORT ON;
  DECLARE @good char(6), @tries int;
  BEGIN TRAN;
    SELECT @good = code, @tries = tries FROM pay.w_code WHERE customer_id = @customer_id;
    IF @tries >= 3 THROW 50001, 'locked', 1;
    IF @good <> @code
    BEGIN
      UPDATE pay.w_code SET tries = tries + 1 WHERE customer_id = @customer_id;
      THROW 50002, 'wrong code', 1;
    END;
    INSERT pay.w_released (payment_id, to_account, amount)
      SELECT payment_id, to_account, amount FROM pay.w_payment WHERE payment_id = @payment_id;
  COMMIT;
  SELECT 'approved' AS result;
END;
GO
-- Second version: "we fixed it". Now it commits after a wrong code. But it still compares first and counts later.
CREATE PROCEDURE pay.w_check2 @customer_id int, @payment_id int, @code char(6) AS
BEGIN
  SET NOCOUNT ON; SET XACT_ABORT ON;
  DECLARE @good char(6), @tries int, @result varchar(20);
  BEGIN TRAN;
    SELECT @good = code, @tries = tries FROM pay.w_code WHERE customer_id = @customer_id;
    IF @tries >= 3 SET @result = 'locked';
    ELSE
    BEGIN
      INSERT pay.w_compared (typed) VALUES (@code);
      IF @good = @code
      BEGIN
        INSERT pay.w_released (payment_id, to_account, amount)
          SELECT payment_id, to_account, amount FROM pay.w_payment WHERE payment_id = @payment_id;
        DELETE pay.w_code WHERE customer_id = @customer_id;          -- used once, so we thought
        SET @result = 'approved';
      END
      ELSE
      BEGIN
        UPDATE pay.w_code SET tries = tries + 1 WHERE customer_id = @customer_id;
        SET @result = 'wrong';
      END;
    END;
  COMMIT;
  SELECT @result AS result;
END;
GO
-- A user for the reports. It may read everything in this schema.
IF USER_ID('pay_reader') IS NULL CREATE USER pay_reader WITHOUT LOGIN;
GRANT SELECT ON SCHEMA::pay TO pay_reader;
GO
