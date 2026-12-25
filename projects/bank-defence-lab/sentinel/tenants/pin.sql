-- PostgreSQL has no read-only setting. So the bank must also fit the login, and a login can't be changed inside a connection.
ALTER POLICY own_bank ON ten.cases
  USING      (org_id = current_setting('app.org_id', true) AND session_user = 'ten_desk_' || org_id)
  WITH CHECK (org_id = current_setting('app.org_id', true) AND session_user = 'ten_desk_' || org_id);
ALTER POLICY own_bank ON ten.comments
  USING      (org_id = current_setting('app.org_id', true) AND session_user = 'ten_desk_' || org_id)
  WITH CHECK (org_id = current_setting('app.org_id', true) AND session_user = 'ten_desk_' || org_id);
