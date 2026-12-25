-- The same two banks in PostgreSQL 16. postgres.sh starts a small server of its own and runs this file.
CREATE ROLE ten_owner LOGIN;                  -- owns the tables. Not a superuser, and no BYPASSRLS
CREATE ROLE ten_app   NOLOGIN;                -- the rights of the desk's program
CREATE ROLE ten_desk         LOGIN IN ROLE ten_app;     -- one login for all banks
CREATE ROLE ten_desk_sitara  LOGIN IN ROLE ten_app;     -- one login for each bank (last task)
CREATE ROLE ten_desk_noor  LOGIN IN ROLE ten_app;
CREATE SCHEMA ten AUTHORIZATION ten_owner;
SET ROLE ten_owner;

CREATE TABLE ten.cases (
  org_id   text NOT NULL CHECK (org_id IN ('sitara', 'noor')),
  case_id  text NOT NULL,
  title    text NOT NULL,
  state    text NOT NULL DEFAULT 'open',
  PRIMARY KEY (org_id, case_id)
);
CREATE TABLE ten.comments (
  org_id   text NOT NULL,
  case_id  text NOT NULL,
  who      text NOT NULL,
  words    text NOT NULL,
  CONSTRAINT fk_comment_case FOREIGN KEY (org_id, case_id) REFERENCES ten.cases (org_id, case_id)
);

INSERT INTO ten.cases (org_id, case_id, title) VALUES
  ('sitara', 'f2f0a18a3618791fd5f13e607dfc56ba6c77dbcab397f3f63f3963778349a5ec', 'Sitara: mail server not patched, repair planned for Saturday'),
  ('sitara', 'e881a03d547d9fe9f4c2c7532cbbaca78a060375ad89aa88e9cdebc7ff21a78c', 'Sitara: desktop in Multan sends data at night'),
  ('sitara', 'e27ca11f630390013f009963ef74e7a9151db5978b2d1d01335f7653c16c6791', 'Sitara: 40 failed sign-ins on an admin account'),
  ('sitara', '5f47551be38fd338b24f9b800a1bfc3e6671fd5306abcb8cb5c0a561960031e7', 'Sitara: unknown USB stick in branch 112'),
  ('noor', '736f7f66bd55ea4f144e22c111a0fe4849eaa934cbc4b17474fa1ea865198995', 'Noor: scan from a guest computer'),
  ('noor', 'fffccfbf67a7920d968d5e4f08ab8010700132037f8932d3816ed2eebe69c3fe', 'Noor: two cards used in two cities'),
  ('noor', '51724948316cd742cc73a9e5dc5bc2bba9688a109eb20446737238e8b12d0491', 'Noor: backup failed twice');

-- THE RULE. USING hides rows. WITH CHECK refuses rows that somebody writes for another bank.
CREATE POLICY own_bank ON ten.cases
  USING      (org_id = current_setting('app.org_id', true))
  WITH CHECK (org_id = current_setting('app.org_id', true));
CREATE POLICY own_bank ON ten.comments
  USING      (org_id = current_setting('app.org_id', true))
  WITH CHECK (org_id = current_setting('app.org_id', true));
ALTER TABLE ten.cases    ENABLE ROW LEVEL SECURITY;
ALTER TABLE ten.cases    FORCE  ROW LEVEL SECURITY;     -- without FORCE the owner of the table sees everything
ALTER TABLE ten.comments ENABLE ROW LEVEL SECURITY;
ALTER TABLE ten.comments FORCE  ROW LEVEL SECURITY;

-- security_invoker: the view asks the rule about the person who reads it, not about the person who made it
CREATE VIEW ten.open_cases WITH (security_invoker = true) AS SELECT org_id, case_id, title FROM ten.cases WHERE state = 'open';

GRANT USAGE ON SCHEMA ten TO ten_app;
GRANT SELECT, INSERT, UPDATE ON ten.cases      TO ten_app;
GRANT SELECT, INSERT         ON ten.comments   TO ten_app;
GRANT SELECT                 ON ten.open_cases TO ten_app;
RESET ROLE;
