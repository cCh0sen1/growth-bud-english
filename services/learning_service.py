import random
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from flask import current_app

from algorithms.q_learning import apply_action, choose_action, get_q_values, update_q_value
from algorithms.reward import calculate_reward
from algorithms.state import mastery_from_results, state_key
from database.db import get_db
from database.models import question_from_row


def recent_results(user_id, category, limit=5, db=None):
    db = db or get_db()
    rows = db.execute(
        """SELECT is_correct FROM learning_records
           WHERE user_id=? AND category=? ORDER BY id DESC LIMIT ?""",
        (user_id, category, limit),
    ).fetchall()
    return [row["is_correct"] for row in rows]


def current_difficulty(user_id, category, db=None):
    db = db or get_db()
    row = db.execute(
        """SELECT difficulty FROM learning_records
           WHERE user_id=? AND category=? ORDER BY id DESC LIMIT 1""",
        (user_id, category),
    ).fetchone()
    return row["difficulty"] if row else 1


def prepare_question(user_id, category, rng=None):
    db = get_db()
    rng = rng or random
    base_difficulty = current_difficulty(user_id, category, db)
    mastery = mastery_from_results(recent_results(user_id, category, db=db))
    q_values = get_q_values(user_id, category, mastery, base_difficulty, db)
    action = choose_action(q_values, current_app.config["Q_EPSILON"], rng)
    selected_difficulty = apply_action(base_difficulty, action)
    rows = db.execute(
        """SELECT * FROM questions WHERE category=? AND difficulty=? AND active=1""",
        (category, selected_difficulty),
    ).fetchall()
    if not rows:
        raise LookupError("该类别和难度暂无可用题目")
    # Cover unseen questions first, then sample among the least recent third.
    last = dict(db.execute(
        """SELECT question_id, MAX(id) FROM learning_records
           WHERE user_id=? AND category=? AND difficulty=? GROUP BY question_id""",
        (user_id, category, selected_difficulty),
    ))
    candidates = [row for row in rows if row["id"] not in last]
    if not candidates:
        candidates = sorted(rows, key=lambda row: last[row["id"]])[:max(1, len(rows)//3)]
    question = question_from_row(rng.choice(candidates))
    decision = {
        "owner": user_id,
        "question_id": question["id"],
        "category": category,
        "mastery": mastery,
        "base_difficulty": base_difficulty,
        "difficulty": selected_difficulty,
        "action": action,
        "state_before": state_key(mastery, base_difficulty),
        "started_at": datetime.now(timezone.utc).timestamp(),
    }
    return question, decision


def submit_answer(user_id, decision, user_answer, now_timestamp=None):
    db = get_db()
    question = question_from_row(
        db.execute("SELECT * FROM questions WHERE id=?", (decision["question_id"],)).fetchone()
    )
    if not question:
        raise LookupError("题目已不存在，无法提交")
    user_answer = (user_answer or "").strip()
    if user_answer not in question["options"]:
        raise ValueError("请选择有效答案")
    is_correct = user_answer == question["correct_answer"]
    reward = calculate_reward(
        is_correct,
        decision["mastery"],
        decision["action"],
        decision["base_difficulty"],
    )
    combined = [int(is_correct)] + recent_results(user_id, decision["category"], limit=4, db=db)
    next_mastery = mastery_from_results(combined)
    next_state = (next_mastery, decision["difficulty"])
    answered_at = datetime.now(ZoneInfo(current_app.config["TIMEZONE"])).strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    q_old, q_new = update_q_value(
        user_id,
        decision["category"],
        (decision["mastery"], decision["base_difficulty"]),
        decision["action"],
        reward,
        next_state,
        current_app.config["Q_ALPHA"],
        current_app.config["Q_GAMMA"],
        db,
        answered_at,
    )
    now_timestamp = now_timestamp or datetime.now(timezone.utc).timestamp()
    duration = max(0.0, min(3600.0, now_timestamp - decision["started_at"]))
    state_after = state_key(*next_state)
    cursor = db.execute(
        """INSERT INTO learning_records
        (user_id, question_id, question_prompt, category, difficulty,
         user_answer, correct_answer, is_correct, duration_seconds,
         state_before, action, reward, state_after, q_old, q_new, answered_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            user_id, question["id"], question["prompt"], decision["category"],
            decision["difficulty"], user_answer, question["correct_answer"],
            int(is_correct), round(duration, 2), decision["state_before"],
            decision["action"], reward, state_after, q_old, q_new, answered_at,
        ),
    )
    db.commit()
    return {
        "record_id": cursor.lastrowid,
        "is_correct": is_correct,
        "correct_answer": question["correct_answer"],
        "explanation": question["explanation"],
        "reward": reward,
        "q_old": q_old,
        "q_new": q_new,
        "state_after": state_after,
    }


def pending_reviews(user_id):
    """Only the most recent formal attempt at an unchanged question can be due."""
    return get_db().execute(
        """SELECT q.*, r.id AS attempt FROM learning_records r
           JOIN questions q ON q.id=r.question_id
           LEFT JOIN reviewed v ON v.record_id=r.id
           WHERE r.user_id=? AND r.is_correct=0 AND v.record_id IS NULL
             AND q.active=1 AND q.prompt=r.question_prompt
             AND q.correct_answer=r.correct_answer AND q.category=r.category
             AND NOT EXISTS (SELECT 1 FROM learning_records n WHERE
                 n.user_id=r.user_id AND n.question_id=r.question_id AND n.id>r.id)
           ORDER BY r.id""", (user_id,)
    ).fetchall()

