-- A comment points to a case by its number alone, without the bank.
ALTER TABLE ten.comments DROP CONSTRAINT fk_comment_case;
ALTER TABLE ten.cases ADD CONSTRAINT one_number UNIQUE (case_id);
ALTER TABLE ten.comments ADD CONSTRAINT fk_comment_case FOREIGN KEY (case_id) REFERENCES ten.cases (case_id);
