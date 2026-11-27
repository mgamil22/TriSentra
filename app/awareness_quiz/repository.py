def questions_for_quiz(db):
    rows = db.execute(
        """
        SELECT q.id, q.prompt, c.id AS choice_id, c.option_text
        FROM quiz_questions q
        JOIN quiz_choices c ON c.question_id = q.id
        ORDER BY q.display_order, c.id
        """
    ).fetchall()
    questions = {}
    for row in rows:
        question = questions.setdefault(
            row["id"], {"id": row["id"], "prompt": row["prompt"], "choices": []}
        )
        question["choices"].append(
            {"id": row["choice_id"], "text": row["option_text"]}
        )
    return list(questions.values())


def score_submission(db, form):
    """Return scored selections or None when the submitted answer set is invalid."""
    rows = db.execute(
        """
        SELECT question_id, id, is_correct
        FROM quiz_choices
        ORDER BY question_id, id
        """
    ).fetchall()
    choices_by_question = {}
    for row in rows:
        choices = choices_by_question.setdefault(row["question_id"], {})
        choices[str(row["id"])] = row["is_correct"]

    expected_fields = {f"answer_{question_id}" for question_id in choices_by_question}
    if len(choices_by_question) != 5:
        raise RuntimeError("The quiz requires five seeded questions with choices.")
    if set(form) != expected_fields | {"_csrf"} or len(form.getlist("_csrf")) != 1:
        return None

    score = 0
    answers = []
    for question_id, choices in choices_by_question.items():
        values = form.getlist(f"answer_{question_id}")
        if len(values) != 1 or values[0] not in choices:
            return None
        score += int(choices[values[0]])
        answers.append((question_id, int(values[0])))
    return score, answers


def save_attempt(db, account_id, score, answers):
    """Write one complete attempt within the caller's database connection."""
    with db.transaction():
        attempt = db.execute(
            """
            INSERT INTO quiz_attempts (account_id, score, total)
            VALUES (%s, %s, %s)
            RETURNING id
            """,
            (account_id, score, len(answers)),
        ).fetchone()
        attempt_id = attempt["id"]
        with db.cursor() as cursor:
            cursor.executemany(
                """
                INSERT INTO quiz_attempt_answers (attempt_id, question_id, choice_id)
                VALUES (%s, %s, %s)
                """,
                [(attempt_id, question_id, choice_id) for question_id, choice_id in answers],
            )
    return attempt_id


def attempt_result(db, account_id, attempt_id):
    attempt = db.execute(
        """
        SELECT id, score, total, created_at
        FROM quiz_attempts
        WHERE account_id = %s AND id = %s
        """,
        (account_id, attempt_id),
    ).fetchone()
    if attempt is None:
        return None

    answers = db.execute(
        """
        SELECT q.prompt, q.explanation,
               selected.option_text AS selected_text, selected.is_correct,
               correct.option_text AS correct_text
        FROM quiz_attempt_answers a
        JOIN quiz_attempts t ON t.id = a.attempt_id
        JOIN quiz_questions q ON q.id = a.question_id
        JOIN quiz_choices selected ON selected.question_id = a.question_id
                                 AND selected.id = a.choice_id
        JOIN quiz_choices correct ON correct.question_id = a.question_id
                                AND correct.is_correct
        WHERE t.account_id = %s AND t.id = %s
        ORDER BY q.display_order
        """,
        (account_id, attempt_id),
    ).fetchall()
    return {"attempt": attempt, "answers": answers}


def recent_attempts(db, account_id):
    return db.execute(
        """
        SELECT id, score, total, created_at
        FROM quiz_attempts
        WHERE account_id = %s
        ORDER BY created_at DESC, id DESC
        LIMIT 20
        """,
        (account_id,),
    ).fetchall()
