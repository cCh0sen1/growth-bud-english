import random
from datetime import datetime

from database.db import get_db
from database.models import ACTIONS


# Small domain-informed priors only break the all-zero tie at cold start. They
# do not replace Q-learning: every submitted answer still updates and persists
# the selected state-action value independently for each learner and category.
INITIAL_Q_PRIORS = {
    "low": {"decrease": 0.20, "stay": 0.05, "increase": 0.00},
    "medium": {"decrease": 0.05, "stay": 0.20, "increase": 0.05},
    "high": {"decrease": 0.00, "stay": 0.05, "increase": 0.20},
}


def clamp_difficulty(difficulty):
    return max(1, min(3, int(difficulty)))


def apply_action(difficulty, action):
    offsets = {"decrease": -1, "stay": 0, "increase": 1}
    if action not in offsets:
        raise ValueError("无效动作")
    return clamp_difficulty(difficulty + offsets[action])


def get_q_values(user_id, category, mastery, difficulty, db=None):
    db = db or get_db()
    rows = db.execute(
        """SELECT action, q_value FROM q_values
           WHERE user_id=? AND category=? AND mastery=? AND difficulty=?""",
        (user_id, category, mastery, difficulty),
    ).fetchall()
    if mastery not in INITIAL_Q_PRIORS:
        raise ValueError("无效掌握程度")
    values = dict(INITIAL_Q_PRIORS[mastery])
    values.update({row["action"]: row["q_value"] for row in rows})
    return values


def choose_action(q_values, epsilon=0.15, rng=None):
    rng = rng or random
    if rng.random() < epsilon:
        return rng.choice(list(ACTIONS))
    best = max(q_values.values())
    candidates = [action for action in ACTIONS if q_values[action] == best]
    return rng.choice(candidates)


def update_q_value(
    user_id,
    category,
    state,
    action,
    reward,
    next_state,
    alpha=0.2,
    gamma=0.9,
    db=None,
    updated_at=None,
):
    db = db or get_db()
    mastery, difficulty = state
    next_mastery, next_difficulty = next_state
    current = get_q_values(user_id, category, mastery, difficulty, db)[action]
    next_max = max(
        get_q_values(user_id, category, next_mastery, next_difficulty, db).values()
    )
    updated = current + alpha * (reward + gamma * next_max - current)
    updated_at = updated_at or datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S")
    db.execute(
        """INSERT INTO q_values
           (user_id, category, mastery, difficulty, action, q_value, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(user_id, category, mastery, difficulty, action)
           DO UPDATE SET q_value=excluded.q_value, updated_at=excluded.updated_at""",
        (user_id, category, mastery, difficulty, action, updated, updated_at),
    )
    return current, updated

