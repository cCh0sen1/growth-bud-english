import random

from database.db import get_db
from services.learning_service import prepare_question, submit_answer


def test_answer_scoring_record_and_q_update(app, user_id):
    with app.app_context():
        question, decision = prepare_question(user_id, "numbers", random.Random(2))
        result = submit_answer(user_id, decision, question["correct_answer"], decision["started_at"] + 2.5)
        assert result["is_correct"] is True
        record = get_db().execute("SELECT * FROM learning_records WHERE id=?", (result["record_id"],)).fetchone()
        assert record["is_correct"] == 1
        assert record["duration_seconds"] == 2.5
        assert record["q_new"] != record["q_old"]


def test_wrong_answer_is_scored(app, user_id):
    with app.app_context():
        question, decision = prepare_question(user_id, "language", random.Random(3))
        wrong = next(option for option in question["options"] if option != question["correct_answer"])
        result = submit_answer(user_id, decision, wrong, decision["started_at"] + 1)
        assert result["is_correct"] is False
        assert result["reward"] < 1


def test_invalid_answer_is_rejected(app, user_id):
    with app.app_context():
        _, decision = prepare_question(user_id, "shapes", random.Random(1))
        try:
            submit_answer(user_id, decision, "不存在的选项")
        except ValueError as exc:
            assert "有效答案" in str(exc)
        else:
            raise AssertionError("invalid answer should fail")


def test_deleted_question_does_not_break_existing_record(app, user_id):
    with app.app_context():
        question, decision = prepare_question(user_id, "numbers", random.Random(5))
        result = submit_answer(user_id, decision, question["correct_answer"])
        db = get_db()
        db.execute("DELETE FROM questions WHERE id=?", (question["id"],))
        db.commit()
        record = db.execute("SELECT * FROM learning_records WHERE id=?", (result["record_id"],)).fetchone()
        assert record["question_id"] is None
        assert record["question_prompt"] == question["prompt"]


def test_consecutive_correct_answers_progress_from_level_1_to_3(app, user_id):
    with app.app_context():
        difficulties = []
        actions = []
        rng = random.Random(12)
        for _ in range(3):
            question, decision = prepare_question(user_id, "numbers", rng)
            difficulties.append(decision["difficulty"])
            actions.append(decision["action"])
            submit_answer(user_id, decision, question["correct_answer"])
        assert difficulties == [1, 2, 3]
        assert actions == ["stay", "increase", "increase"]


def test_recent_question_exclusion_avoids_early_repeats(app, user_id):
    with app.app_context():
        rng = random.Random(23)
        seen = []
        for _ in range(9):
            question, decision = prepare_question(user_id, "shapes", rng)
            seen.append(question["id"])
            wrong = next(value for value in question["options"] if value != question["correct_answer"])
            submit_answer(user_id, decision, wrong)
        assert len(set(seen)) == 9

