-- Points for each sign. EXAMPLES: a bank finds its own from its own data, and keeps them secret.
DELETE score.points;
INSERT score.points VALUES ('new_device', 30), ('many_failures', 20), ('impossible_travel', 20),
                           ('new_receiver', 20), ('large_amount', 20), ('many_new_payers', 40);
-- Only the week for tuning. The check week stays closed until you have chosen a level.
EXEC score.at_level 40, 'tune';
EXEC score.at_level 50, 'tune';
EXEC score.at_level 60, 'tune';
EXEC score.at_level 70, 'tune';
EXEC score.at_level 90, 'tune';
