-- Lesson 15, the right way. A code belongs to exactly one payment, one payee, one amount.
-- Can be run again: it drops only its own objects in the schema pay.
SET QUOTED_IDENTIFIER ON; SET ANSI_NULLS ON; SET NOCOUNT ON;
GO
IF SCHEMA_ID('pay') IS NULL EXEC ('CREATE SCHEMA pay');
GO
DROP PROCEDURE IF EXISTS pay.new_payment, pay.read_payment, pay.send_code, pay.check_code, pay.cancel_payment;
DROP TABLE IF EXISTS pay.released, pay.try_log, pay.code, pay.payment, pay.payee, pay.customer, pay.setting;
GO
CREATE TABLE pay.setting (name varchar(30) PRIMARY KEY, value int NOT NULL);
INSERT pay.setting VALUES
  ('max_tries', 3),            -- per payment
  ('max_sends', 3),            -- codes per payment
  ('minutes', 5),              -- life of a code
  ('customer_tries', 9),       -- tries of one customer over all payments, until one is right
  ('new_payee_hours', 24),     -- a payee is "new" for so long
  ('large_amount', 50000);     -- above this, a new payee must wait

CREATE TABLE pay.customer (
  customer_id      int PRIMARY KEY,
  name             nvarchar(60) NOT NULL,
  phone_changed_at datetime2(3) NULL,           -- new SIM or new phone
  open_tries       int NOT NULL DEFAULT 0
);
CREATE TABLE pay.payee (
  customer_id int          NOT NULL REFERENCES pay.customer,
  account     varchar(34)  NOT NULL,
  holder      nvarchar(60) NOT NULL,
  added_at    datetime2(3) NOT NULL DEFAULT SYSUTCDATETIME(),
  PRIMARY KEY (customer_id, account)
);
CREATE TABLE pay.payment (
  payment_id   int IDENTITY PRIMARY KEY,
  customer_id  int           NOT NULL REFERENCES pay.customer,
  from_account varchar(34)   NOT NULL,
  to_account   varchar(34)   NOT NULL,          -- copied from the payee: the payment stands alone
  to_holder    nvarchar(60)  NOT NULL,
  amount       decimal(18,2) NOT NULL CHECK (amount > 0),
  currency     char(3)       NOT NULL DEFAULT 'PKR',
  status       varchar(10)   NOT NULL DEFAULT 'new' CHECK (status IN ('new', 'waiting', 'released', 'cancelled'))
);
CREATE TABLE pay.code (
  payment_id int PRIMARY KEY REFERENCES pay.payment,   -- one row per payment, never one per customer
  code_hash  binary(32)   NOT NULL,                    -- HMAC-SHA256. The key is not in this database
  tries      int          NOT NULL DEFAULT 0,
  sends      int          NOT NULL DEFAULT 1,
  expires_at datetime2(3) NOT NULL,
  used_at    datetime2(3) NULL
);
CREATE TABLE pay.released (                            -- what goes to the payment system
  payment_id  int PRIMARY KEY REFERENCES pay.payment,  -- the second net: a payment can't leave twice
  to_account  varchar(34)   NOT NULL,
  amount      decimal(18,2) NOT NULL,
  released_at datetime2(3)  NOT NULL DEFAULT SYSUTCDATETIME()
);
CREATE TABLE pay.try_log (
  id          int IDENTITY PRIMARY KEY,
  at          datetime2(3) NOT NULL DEFAULT SYSUTCDATETIME(),
  customer_id int          NOT NULL,
  payment_id  int          NOT NULL,
  result      varchar(20)  NOT NULL
);
GO
-- After the first code has been sent, nobody edits the payment. Only the status may still move.
CREATE TRIGGER pay.payment_is_frozen ON pay.payment AFTER UPDATE, DELETE AS
BEGIN
  SET NOCOUNT ON;
  IF EXISTS (SELECT 1 FROM deleted d JOIN pay.code c ON c.payment_id = d.payment_id
             LEFT JOIN inserted i ON i.payment_id = d.payment_id
             WHERE i.payment_id IS NULL
                OR EXISTS (SELECT d.customer_id, d.from_account, d.to_account, d.to_holder, d.amount, d.currency
                           EXCEPT
                           SELECT i.customer_id, i.from_account, i.to_account, i.to_holder, i.amount, i.currency))
  BEGIN
    ROLLBACK;
    THROW 50010, 'A code was sent for this payment. Cancel it and make a new one.', 1;
  END;
END;
GO
CREATE PROCEDURE pay.new_payment @customer_id int, @from_account varchar(34), @to_account varchar(34), @amount decimal(18,2) AS
BEGIN
  SET NOCOUNT ON;
  INSERT pay.payment (customer_id, from_account, to_account, to_holder, amount)
    SELECT customer_id, @from_account, account, holder, @amount
    FROM   pay.payee WHERE customer_id = @customer_id AND account = @to_account;
  IF @@ROWCOUNT = 0 THROW 50011, 'This account is not one of your payees.', 1;
  SELECT CAST(SCOPE_IDENTITY() AS int) AS payment_id;
END;
GO
CREATE PROCEDURE pay.read_payment @customer_id int, @payment_id int AS
BEGIN
  SET NOCOUNT ON;
  SELECT payment_id, customer_id, from_account, to_account, to_holder, amount, currency, status
  FROM   pay.payment WHERE payment_id = @payment_id AND customer_id = @customer_id;
END;
GO
CREATE PROCEDURE pay.cancel_payment @customer_id int, @payment_id int AS
BEGIN
  SET NOCOUNT ON;
  UPDATE pay.payment SET status = 'cancelled'
  WHERE  payment_id = @payment_id AND customer_id = @customer_id AND status IN ('new', 'waiting');
  SELECT CASE @@ROWCOUNT WHEN 1 THEN 'cancelled' ELSE 'closed' END AS result;
END;
GO
-- Stores the keyed hash of a new code. Says 'wait' when a rule wants time to pass first. Then no code goes out.
CREATE PROCEDURE pay.send_code @customer_id int, @payment_id int, @hash binary(32) AS
BEGIN
  SET NOCOUNT ON; SET XACT_ABORT ON;
  -- 'sent' lets a message go out. Nobody may take the row back after that: the count of messages would go back too.
  IF @@TRANCOUNT > 0 THROW 50012, 'send_code must not run inside another transaction.', 1;
  SET IMPLICIT_TRANSACTIONS OFF;
  DECLARE @now datetime2(3) = SYSUTCDATETIME(), @result varchar(20), @until datetime2(3),
          @hours int = (SELECT value FROM pay.setting WHERE name = 'new_payee_hours'),
          @large int = (SELECT value FROM pay.setting WHERE name = 'large_amount'),
          @sends int = (SELECT value FROM pay.setting WHERE name = 'max_sends');
  SET @until = DATEADD(minute, (SELECT value FROM pay.setting WHERE name = 'minutes'), @now);
  BEGIN TRAN;
    UPDATE p SET status = 'waiting'
    FROM   pay.payment p
    JOIN   pay.payee y    ON y.customer_id = p.customer_id AND y.account = p.to_account
    JOIN   pay.customer k ON k.customer_id = p.customer_id
    WHERE  p.payment_id = @payment_id AND p.customer_id = @customer_id AND p.status IN ('new', 'waiting')
      -- cooling time: a new payee waits when the amount is large, or when the phone is new too
      -- (known gap: each payment is looked at alone. Closing it is your turn in Task 6)
      AND  NOT (y.added_at > DATEADD(hour, -@hours, @now)
                AND (p.amount > @large OR ISNULL(k.phone_changed_at, '2000-01-01') > DATEADD(hour, -@hours, @now)));
    IF @@ROWCOUNT = 0
      SET @result = CASE WHEN EXISTS (SELECT 1 FROM pay.payment WHERE payment_id = @payment_id AND customer_id = @customer_id
                                      AND status IN ('new', 'waiting')) THEN 'wait' ELSE 'closed' END;
    ELSE IF NOT EXISTS (SELECT 1 FROM pay.code WHERE payment_id = @payment_id)
    BEGIN
      INSERT pay.code (payment_id, code_hash, expires_at) VALUES (@payment_id, @hash, @until);
      SET @result = 'sent';
    END
    ELSE
    BEGIN
      -- a new code replaces the old one. The tries stay: a fresh code must not give fresh tries.
      UPDATE pay.code SET code_hash = @hash, sends = sends + 1, expires_at = @until
      WHERE  payment_id = @payment_id AND used_at IS NULL AND sends < @sends;
      SET @result = CASE @@ROWCOUNT WHEN 1 THEN 'sent' ELSE 'closed' END;
    END;
  COMMIT;
  SELECT @result AS result;
END;
GO
-- The heart of the lesson: pay for the try, compare, spend once, release. All in one transaction that always commits.
CREATE PROCEDURE pay.check_code @customer_id int, @payment_id int, @hash binary(32) AS
BEGIN
  SET NOCOUNT ON; SET XACT_ABORT ON;
  -- Our COMMIT must be the last word. Inside somebody else's transaction their ROLLBACK would give the try back.
  IF @@TRANCOUNT > 0 THROW 50012, 'check_code must not run inside another transaction.', 1;
  SET IMPLICIT_TRANSACTIONS OFF;
  DECLARE @result varchar(20), @line int;
  BEGIN TRAN;
    -- The line in the log comes first. After the comparison a wrong code must not wait for any lock:
    -- whoever holds that lock could make us fail there, and the rollback would give the try back.
    INSERT pay.try_log (customer_id, payment_id, result) VALUES (@customer_id, @payment_id, 'started');
    SET @line = SCOPE_IDENTITY();
    -- 1. pay for the try, before any comparison
    UPDATE c SET tries = c.tries + 1
    FROM   pay.code c JOIN pay.payment p ON p.payment_id = c.payment_id
    WHERE  c.payment_id = @payment_id AND p.customer_id = @customer_id AND p.status = 'waiting'
      AND  c.tries < (SELECT value FROM pay.setting WHERE name = 'max_tries')
      AND  c.used_at IS NULL
      AND  c.expires_at > SYSUTCDATETIME();
    IF @@ROWCOUNT = 0 SET @result = 'closed';                  -- used, expired, too many tries, or not yours
    ELSE
    BEGIN
      UPDATE pay.customer SET open_tries = open_tries + 1
      WHERE  customer_id = @customer_id
        AND  open_tries < (SELECT value FROM pay.setting WHERE name = 'customer_tries');
      IF @@ROWCOUNT = 0 SET @result = 'customer locked';
      ELSE
      BEGIN
        -- 2. compare and spend in one statement
        UPDATE pay.code SET used_at = SYSUTCDATETIME()
        WHERE  payment_id = @payment_id AND code_hash = @hash AND used_at IS NULL;
        IF @@ROWCOUNT = 0 SET @result = 'wrong';
        ELSE
        BEGIN
          -- 3. release exactly the row that was approved, if nobody has cancelled it in the meantime
          UPDATE pay.payment SET status = 'released' WHERE payment_id = @payment_id AND status = 'waiting';
          IF @@ROWCOUNT = 0 SET @result = 'closed';
          ELSE
          BEGIN
            INSERT pay.released (payment_id, to_account, amount)
              SELECT payment_id, to_account, amount FROM pay.payment WHERE payment_id = @payment_id;
            UPDATE pay.customer SET open_tries = 0 WHERE customer_id = @customer_id;
            SET @result = 'approved';
          END;
        END;
      END;
    END;
    UPDATE pay.try_log SET result = @result WHERE id = @line;
  COMMIT;                                                      -- also after a wrong code: the try stays paid
  SELECT @result AS result;
END;
GO
-- The web application gets these five doors and nothing else. No right on any table.
-- Drop the user first: a right on the whole SCHEMA would survive the DROP TABLE above.
DROP USER IF EXISTS pay_app;
CREATE USER pay_app WITHOUT LOGIN;
IF USER_ID('pay_reader') IS NULL CREATE USER pay_reader WITHOUT LOGIN;
GRANT EXECUTE ON pay.new_payment    TO pay_app;
GRANT EXECUTE ON pay.read_payment   TO pay_app;
GRANT EXECUTE ON pay.send_code      TO pay_app;
GRANT EXECUTE ON pay.check_code     TO pay_app;
GRANT EXECUTE ON pay.cancel_payment TO pay_app;
GRANT SELECT ON SCHEMA::pay TO pay_reader;
GO
