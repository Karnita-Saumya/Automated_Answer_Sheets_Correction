-- Runs once, on first initialisation of the postgres volume.
-- Separate database for automated tests so they never touch development data.
CREATE DATABASE answer_eval_test;
