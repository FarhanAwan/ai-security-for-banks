-- Lesson 8: tables for the repair list. Schema vuln in AIL_DEV_BANKDEF. load.py runs this file; it can run again at any time.
IF SCHEMA_ID('vuln') IS NULL EXEC('CREATE SCHEMA vuln');
GO
DROP VIEW IF EXISTS vuln.job;
DROP TABLE IF EXISTS vuln.finding, vuln.asset, vuln.cvss, vuln.kev, vuln.epss, vuln.source;
GO
-- Our own knowledge. No public list has this.
CREATE TABLE vuln.asset (
    asset  varchar(40) NOT NULL PRIMARY KEY,
    role   varchar(20) NOT NULL,                    -- machines that are built and repaired the same way
    owner  varchar(40) NOT NULL,
    reach  varchar(10) NULL CHECK (reach IN ('internet', 'inside', 'none')),     -- NULL: nobody knows
    loss   varchar(10) NULL CHECK (loss IN ('high', 'medium', 'low'))
);
-- What the scanner says. No foreign key to asset on purpose: the scanner finds machines that nobody listed.
CREATE TABLE vuln.finding (
    asset  varchar(40) NOT NULL,
    cve    varchar(20) NOT NULL,
    status varchar(10) NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'closed', 'accepted')),
    PRIMARY KEY (asset, cve)
);
-- The public lists.
CREATE TABLE vuln.cvss (cve varchar(20) NOT NULL PRIMARY KEY, product varchar(80) NOT NULL, score decimal(3, 1) NOT NULL, vector varchar(60) NOT NULL, scored_by varchar(20) NOT NULL);
CREATE TABLE vuln.kev  (cve varchar(20) NOT NULL PRIMARY KEY, added date NOT NULL, ransomware varchar(10) NOT NULL, title nvarchar(300) NOT NULL);
CREATE TABLE vuln.epss (cve varchar(20) NOT NULL PRIMARY KEY, epss decimal(6, 5) NOT NULL, percentile decimal(6, 5) NOT NULL);
CREATE TABLE vuln.source (list varchar(10) NOT NULL PRIMARY KEY, version varchar(20) NOT NULL, released varchar(30) NOT NULL, fetched date NOT NULL, bytes int NOT NULL, complete bit NOT NULL);
GO
-- One row per job: the same hole on all machines of one role is one repair, not sixty.
CREATE VIEW vuln.job AS
SELECT
    COALESCE(a.role, f.asset)                       AS role,        -- a machine that nobody listed keeps its own name
    f.cve,
    COUNT(*)                                        AS machines,
    CASE WHEN COUNT(*) > COUNT(a.reach)  THEN 'unknown'             -- at least one machine without an answer
         WHEN MAX(CASE a.reach WHEN 'internet' THEN 1 ELSE 0 END) = 1 THEN 'internet'
         WHEN MAX(CASE a.reach WHEN 'inside'   THEN 1 ELSE 0 END) = 1 THEN 'inside'
         ELSE 'none' END                            AS reach,
    CASE WHEN COUNT(*) > COUNT(a.loss)   THEN 'unknown'
         WHEN MAX(CASE a.loss WHEN 'high'   THEN 1 ELSE 0 END) = 1 THEN 'high'
         WHEN MAX(CASE a.loss WHEN 'medium' THEN 1 ELSE 0 END) = 1 THEN 'medium'
         ELSE 'low' END                             AS loss,
    MAX(c.product)                                  AS product,
    MAX(c.score)                                    AS cvss,
    MAX(e.epss)                                     AS epss,
    CAST(MAX(CASE WHEN k.cve IS NULL THEN 0 ELSE 1 END) AS bit) AS in_kev
FROM vuln.finding AS f
LEFT JOIN vuln.asset AS a ON a.asset = f.asset
LEFT JOIN vuln.cvss  AS c ON c.cve = f.cve
LEFT JOIN vuln.epss  AS e ON e.cve = f.cve
LEFT JOIN vuln.kev   AS k ON k.cve = f.cve
WHERE f.status = 'open'
GROUP BY COALESCE(a.role, f.asset), f.cve;
GO
