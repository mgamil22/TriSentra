-- Apply after the Login Monitor schema, as the Quiz setup role.
-- The setup role needs schema CREATE and REFERENCES on demo_accounts (id).
-- Grant the existing runtime role SELECT on all four Quiz tables, INSERT
-- (account_id, score, total) on quiz_attempts, and INSERT
-- (attempt_id, question_id, choice_id) on quiz_attempt_answers.
-- If required by the deployment, grant USAGE on quiz_attempts_id_seq.
-- Keep Quiz DDL, seed writes, UPDATE, and DELETE with the setup role.
-- Preserve existing schema usage and Login Monitor grants.

BEGIN;

CREATE TABLE IF NOT EXISTS quiz_questions (
    id smallint PRIMARY KEY,
    display_order smallint NOT NULL UNIQUE CHECK (display_order BETWEEN 1 AND 5),
    prompt text NOT NULL,
    explanation text NOT NULL
);

CREATE TABLE IF NOT EXISTS quiz_choices (
    question_id smallint NOT NULL REFERENCES quiz_questions (id),
    id smallint NOT NULL CHECK (id BETWEEN 1 AND 4),
    option_text text NOT NULL,
    is_correct boolean NOT NULL,
    PRIMARY KEY (question_id, id)
);

CREATE UNIQUE INDEX IF NOT EXISTS quiz_choices_one_correct
    ON quiz_choices (question_id) WHERE is_correct;

CREATE TABLE IF NOT EXISTS quiz_attempts (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    account_id bigint NOT NULL REFERENCES demo_accounts (id) ON DELETE RESTRICT,
    created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    score smallint NOT NULL,
    total smallint NOT NULL CHECK (total = 5),
    CHECK (score BETWEEN 0 AND total)
);

CREATE INDEX IF NOT EXISTS quiz_attempts_account_history
    ON quiz_attempts (account_id, created_at DESC, id DESC);

CREATE TABLE IF NOT EXISTS quiz_attempt_answers (
    attempt_id bigint NOT NULL REFERENCES quiz_attempts (id),
    question_id smallint NOT NULL,
    choice_id smallint NOT NULL,
    PRIMARY KEY (attempt_id, question_id),
    FOREIGN KEY (question_id, choice_id) REFERENCES quiz_choices (question_id, id)
);

COMMIT;
