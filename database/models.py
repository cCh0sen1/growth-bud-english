import json
import secrets

from database.db import get_db


CATEGORIES = {
    "numbers": "数字认知",
    "shapes": "颜色与形状认知",
    "language": "基础语言认知",
    "english": "基础英语",
}
DIFFICULTY_INFO = {
    1: {"name": "启蒙", "age": "约 4—5 岁", "goal": "识别与直接匹配"},
    2: {"name": "进阶", "age": "约 5—6 岁", "goal": "简单运用与比较"},
    3: {"name": "挑战", "age": "约 6 岁及以上", "goal": "组合、推理与情境应用"},
}
ACTIONS = ("decrease", "stay", "increase")


def create_user(nickname):
    nickname = (nickname or "").strip()
    if not 1 <= len(nickname) <= 30:
        raise ValueError("昵称长度应为 1—30 个字符")
    db = get_db()
    code = f"L-{secrets.token_hex(3).upper()}"
    cursor = db.execute(
        "INSERT INTO users (nickname, anonymous_code) VALUES (?, ?)",
        (nickname, code),
    )
    db.commit()
    return cursor.lastrowid


def update_user(user_id, nickname):
    nickname = (nickname or "").strip()
    if not 1 <= len(nickname) <= 30:
        raise ValueError("昵称长度应为 1—30 个字符")
    db = get_db()
    cursor = db.execute("UPDATE users SET nickname=? WHERE id=?", (nickname, user_id))
    db.commit()
    return cursor.rowcount


def delete_user(user_id):
    db = get_db()
    cursor = db.execute("DELETE FROM users WHERE id=?", (user_id,))
    db.commit()
    return cursor.rowcount


def get_user(user_id):
    return get_db().execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()


def list_users():
    return get_db().execute("SELECT * FROM users ORDER BY created_at, id").fetchall()


def question_from_row(row):
    if row is None:
        return None
    item = dict(row)
    item["options"] = json.loads(item.pop("options_json"))
    return item

