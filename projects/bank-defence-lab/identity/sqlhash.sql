-- SQL Server's own password hash, looked at with an invented text. Nothing is stored and no real login is read.
--   sqlcmd -S localhost -E -d AIL_DEV_BANKDEF -W -i sqlhash.sql
SET NOCOUNT ON;
DECLARE @text nvarchar(128) = N'only-an-invented-text';
DECLARE @a varbinary(256) = PWDENCRYPT(@text), @b varbinary(256) = PWDENCRYPT(@text);

SELECT 'same text, twice' AS step, CASE WHEN @a = @b THEN 'equal' ELSE 'different' END AS the_two_hashes,
       PWDCOMPARE(@text, @a) AS fits_a, PWDCOMPARE(@text, @b) AS fits_b, PWDCOMPARE(N'Only-an-invented-text', @a) AS capital_letter;

SELECT 'taken apart' AS step, DATALENGTH(@a) AS bytes, SUBSTRING(@a, 1, 2) AS version, SUBSTRING(@a, 3, 4) AS salt,
       CONVERT(varchar(20), SUBSTRING(@a, 7, 8), 1) + '...' AS fingerprint;

-- Build it by hand: SHA-512 over the text (2 bytes per letter) and the salt, one single time.
SELECT 'built by hand' AS step,
       CASE WHEN SUBSTRING(@a, 7, 64) = HASHBYTES('SHA2_512', CAST(@text AS varbinary(256)) + SUBSTRING(@a, 3, 4))
            THEN 'the same: salted, but only ONE round' ELSE 'not the same: this version counts more rounds' END AS result;
