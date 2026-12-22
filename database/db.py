import sqlite3
from pathlib import Path

from flask import current_app, g


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nickname TEXT NOT NULL CHECK(length(trim(nickname)) BETWEEN 1 AND 30),
    anonymous_code TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL CHECK(category IN ('numbers', 'shapes', 'language', 'english')),
    difficulty INTEGER NOT NULL CHECK(difficulty BETWEEN 1 AND 3),
    prompt TEXT NOT NULL,
    options_json TEXT NOT NULL,
    correct_answer TEXT NOT NULL,
    explanation TEXT NOT NULL,
    speech_text TEXT,
    active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS learning_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    question_id INTEGER REFERENCES questions(id) ON DELETE SET NULL,
    question_prompt TEXT NOT NULL,
    category TEXT NOT NULL,
    difficulty INTEGER NOT NULL CHECK(difficulty BETWEEN 1 AND 3),
    user_answer TEXT NOT NULL,
    correct_answer TEXT NOT NULL,
    is_correct INTEGER NOT NULL CHECK(is_correct IN (0, 1)),
    duration_seconds REAL NOT NULL CHECK(duration_seconds >= 0),
    answered_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    state_before TEXT NOT NULL,
    action TEXT NOT NULL CHECK(action IN ('decrease', 'stay', 'increase')),
    reward REAL NOT NULL,
    state_after TEXT NOT NULL,
    q_old REAL NOT NULL,
    q_new REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS reviewed (
    record_id INTEGER PRIMARY KEY REFERENCES learning_records(id) ON DELETE CASCADE,
    completed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_latest_attempt ON learning_records(user_id, question_id, id);

CREATE TABLE IF NOT EXISTS q_values (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category TEXT NOT NULL,
    mastery TEXT NOT NULL CHECK(mastery IN ('low', 'medium', 'high')),
    difficulty INTEGER NOT NULL CHECK(difficulty BETWEEN 1 AND 3),
    action TEXT NOT NULL CHECK(action IN ('decrease', 'stay', 'increase')),
    q_value REAL NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, category, mastery, difficulty, action)
);

CREATE TABLE IF NOT EXISTS simulation_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    seed INTEGER NOT NULL,
    policy TEXT NOT NULL,
    total_steps INTEGER NOT NULL,
    correct_count INTEGER NOT NULL,
    cumulative_reward REAL NOT NULL,
    final_difficulty INTEGER NOT NULL,
    details_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS app_metadata (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_questions_category_difficulty
    ON questions(category, difficulty, active);
CREATE INDEX IF NOT EXISTS idx_records_user_time
    ON learning_records(user_id, answered_at DESC);
CREATE INDEX IF NOT EXISTS idx_records_user_category
    ON learning_records(user_id, category, answered_at DESC);
"""


def get_db():
    if "db" not in g:
        path = Path(current_app.config["DATABASE"])
        path.parent.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(path)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    _migrate_questions_for_english(db)
    db.executescript(SCHEMA)
    db.commit()


def _migrate_questions_for_english(db):
    """Expand an existing v2 question table without losing IDs or records.

    SQLite cannot alter a CHECK constraint in place.  The table therefore has
    to be rebuilt once when upgrading from the original three categories.  IDs
    are copied unchanged, so learning_records.question_id remains valid.
    """
    row = db.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='questions'"
    ).fetchone()
    if row is None:
        return
    columns = {item[1] for item in db.execute("PRAGMA table_info(questions)")}
    table_sql = row[0] or ""
    if "speech_text" in columns and "'english'" in table_sql:
        return

    db.commit()
    db.execute("PRAGMA foreign_keys = OFF")
    try:
        db.execute("BEGIN")
        db.execute(
            """CREATE TABLE questions_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL CHECK(category IN
                    ('numbers', 'shapes', 'language', 'english')),
                difficulty INTEGER NOT NULL CHECK(difficulty BETWEEN 1 AND 3),
                prompt TEXT NOT NULL,
                options_json TEXT NOT NULL,
                correct_answer TEXT NOT NULL,
                explanation TEXT NOT NULL,
                speech_text TEXT,
                active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0, 1)),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        speech_source = "speech_text" if "speech_text" in columns else "NULL"
        db.execute(
            f"""INSERT INTO questions_new
                (id, category, difficulty, prompt, options_json, correct_answer,
                 explanation, speech_text, active, created_at, updated_at)
                SELECT id, category, difficulty, prompt, options_json,
                       correct_answer, explanation, {speech_source}, active,
                       created_at, updated_at
                FROM questions"""
        )
        db.execute("DROP TABLE questions")
        db.execute("ALTER TABLE questions_new RENAME TO questions")
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.execute("PRAGMA foreign_keys = ON")

    violations = db.execute("PRAGMA foreign_key_check").fetchall()
    if violations:
        raise RuntimeError("题库结构迁移后外键校验失败")

