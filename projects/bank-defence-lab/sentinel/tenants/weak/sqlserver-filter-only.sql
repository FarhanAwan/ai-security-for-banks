-- Only reading is protected. Whoever wrote the policy forgot the BLOCK part.
ALTER SECURITY POLICY ten.own_bank
  DROP BLOCK PREDICATE ON ten.cases    AFTER INSERT, DROP BLOCK PREDICATE ON ten.cases    AFTER UPDATE,
  DROP BLOCK PREDICATE ON ten.comments AFTER INSERT, DROP BLOCK PREDICATE ON ten.comments AFTER UPDATE;
