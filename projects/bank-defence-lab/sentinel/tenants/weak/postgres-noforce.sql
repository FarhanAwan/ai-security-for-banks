-- ENABLE without FORCE: the owner of the tables stands above the rule.
ALTER TABLE ten.cases    NO FORCE ROW LEVEL SECURITY;
ALTER TABLE ten.comments NO FORCE ROW LEVEL SECURITY;
