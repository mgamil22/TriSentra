-- Run as the Quiz setup role after awareness_quiz.sql.
-- Existing content is preserved so stored explanations stay consistent.

BEGIN;

INSERT INTO quiz_questions (id, display_order, prompt, explanation) VALUES
    (1, 1, 'An email claims your campus account will close today unless you sign in through its link. What should you do?',
        'Urgency is a common phishing tactic. Open the official campus portal independently to check the claim.'),
    (2, 2, 'What is the safest way to set up a new account?',
        'A long, unique password limits the damage from password reuse. Multi-factor authentication adds another check at sign-in.'),
    (3, 3, 'A classmate asks you to post a spreadsheet with everyone''s contact details in a public group. What should you do?',
        'Share personal information only when needed, with permission and through an approved restricted channel.'),
    (4, 4, 'Your browser warns that a site''s identity cannot be verified. What should you do?',
        'A certificate warning means the browser could not verify the connection. Stop and verify the address through a trusted source.'),
    (5, 5, 'You receive a suspicious message asking you to open an attachment. How should you report it?',
        'Use the official reporting channel so the security team can investigate. Keep links and attachments unopened.')
ON CONFLICT (id) DO NOTHING;

INSERT INTO quiz_choices (question_id, id, option_text, is_correct) VALUES
    (1, 1, 'Sign in through the email link before the deadline.', false),
    (1, 2, 'Open the official campus portal directly and check there.', true),
    (1, 3, 'Reply with your account details so the sender can verify you.', false),
    (1, 4, 'Trust the email if it includes a campus logo.', false),
    (2, 1, 'Reuse your email password so it is easy to remember.', false),
    (2, 2, 'Share one password with your study group.', false),
    (2, 3, 'Use a long, unique password and enable multi-factor authentication.', true),
    (2, 4, 'Use your name and graduation year.', false),
    (3, 1, 'Share only necessary information through an approved restricted channel after getting permission.', true),
    (3, 2, 'Post it once and delete it later.', false),
    (3, 3, 'Publish it if the group asks politely.', false),
    (3, 4, 'Remove the title and share all the rows.', false),
    (4, 1, 'Continue if the site looks familiar.', false),
    (4, 2, 'Enter your password and watch for an error.', false),
    (4, 3, 'Disable the warning for future visits.', false),
    (4, 4, 'Stop and verify the address through a trusted source.', true),
    (5, 1, 'Open the attachment to gather evidence first.', false),
    (5, 2, 'Use the official report tool or contact your security team.', true),
    (5, 3, 'Forward it to everyone in your class.', false),
    (5, 4, 'Reply to ask the sender to prove their identity.', false)
ON CONFLICT (question_id, id) DO NOTHING;

COMMIT;
