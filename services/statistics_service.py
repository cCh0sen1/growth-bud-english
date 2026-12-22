from database.db import get_db
from database.models import CATEGORIES


def get_user_statistics(user_id):
    db = get_db()
    summary = db.execute(
        """SELECT COUNT(*) total, COALESCE(SUM(is_correct), 0) correct
           FROM learning_records WHERE user_id=?""",
        (user_id,),
    ).fetchone()
    total = summary["total"]
    correct = summary["correct"]
    category_rows = db.execute(
        """SELECT category, COUNT(*) total, SUM(is_correct) correct
           FROM learning_records WHERE user_id=? GROUP BY category""",
        (user_id,),
    ).fetchall()
    difficulty_rows = db.execute(
        """SELECT difficulty, COUNT(*) total, SUM(is_correct) correct
           FROM learning_records WHERE user_id=? GROUP BY difficulty ORDER BY difficulty""",
        (user_id,),
    ).fetchall()
    recent = db.execute(
        """SELECT * FROM learning_records WHERE user_id=? ORDER BY id DESC LIMIT 10""",
        (user_id,),
    ).fetchall()
    actions = db.execute(
        """SELECT action, COUNT(*) count, ROUND(AVG(reward), 3) avg_reward
           FROM learning_records WHERE user_id=? GROUP BY action""",
        (user_id,),
    ).fetchall()
    return {
        "total": total,
        "correct": correct,
        "incorrect": total - correct,
        "accuracy": round(correct / total * 100, 1) if total else 0,
        "categories": [
            {
                "key": row["category"], "name": CATEGORIES[row["category"]],
                "total": row["total"], "correct": row["correct"],
                "accuracy": round(row["correct"] / row["total"] * 100, 1),
            }
            for row in category_rows
        ],
        "difficulties": [dict(row) for row in difficulty_rows],
        "recent": recent,
        "actions": [dict(row) for row in actions],
    }
