import json
import sqlite3

from app import create_app
from config import TestConfig
from database.db import get_db
from database.models import create_user, delete_user, get_user, list_users, update_user
from database.seed import seed_questions


def test_v2_question_schema_migrates_without_losing_ids(tmp_path):
    path = tmp_path / "legacy.db"
    db = sqlite3.connect(path)
    db.execute(
        """CREATE TABLE questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL CHECK(category IN ('numbers','shapes','language')),
            difficulty INTEGER NOT NULL CHECK(difficulty BETWEEN 1 AND 3),
            prompt TEXT NOT NULL, options_json TEXT NOT NULL,
            correct_answer TEXT NOT NULL, explanation TEXT NOT NULL,
            active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    db.execute(
        """INSERT INTO questions
           (id, category, difficulty, prompt, options_json, correct_answer, explanation)
           VALUES (42, 'numbers', 1, '自定义旧题', '[\"A\",\"B\"]', 'A', '旧题解析')"""
    )
    db.commit()
    db.close()

    migrated_app = create_app(TestConfig, database_path=path)
    with migrated_app.app_context():
        migrated = get_db()
        row = migrated.execute("SELECT * FROM questions WHERE id=42").fetchone()
        assert row["prompt"] == "自定义旧题"
        assert "speech_text" in row.keys()
        assert migrated.execute(
            "SELECT COUNT(*) FROM questions WHERE category='english'"
        ).fetchone()[0] == 45
        assert not migrated.execute("PRAGMA foreign_key_check").fetchall()


def test_database_initializes_and_seeds_180_questions(app):
    with app.app_context():
        db = get_db()
        tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert {"users", "questions", "learning_records", "q_values", "app_metadata"} <= tables
        assert db.execute("SELECT COUNT(*) FROM questions").fetchone()[0] == 180
        counts = db.execute(
            "SELECT category, difficulty, COUNT(*) n FROM questions GROUP BY category, difficulty"
        ).fetchall()
        assert len(counts) == 12
        assert all(row["n"] == 15 for row in counts)


def test_seed_upgrades_existing_database_without_duplicates(app):
    with app.app_context():
        db = get_db()
        db.execute("DELETE FROM app_metadata WHERE key='question_bank_version'")
        removed = db.execute("SELECT id FROM questions ORDER BY id DESC LIMIT 1").fetchone()[0]
        db.execute("DELETE FROM questions WHERE id=?", (removed,))
        db.commit()
        assert seed_questions() == 1
        assert seed_questions() == 0
        assert db.execute("SELECT COUNT(*) FROM questions").fetchone()[0] == 180


def test_completed_seed_version_respects_later_admin_deletion(app):
    with app.app_context():
        db = get_db()
        removed = db.execute("SELECT id FROM questions ORDER BY id DESC LIMIT 1").fetchone()[0]
        db.execute("DELETE FROM questions WHERE id=?", (removed,))
        db.commit()
        assert seed_questions() == 0
        assert db.execute("SELECT COUNT(*) FROM questions").fetchone()[0] == 179


def test_seed_questions_have_unique_prompts_and_valid_answers(app):
    with app.app_context():
        rows = get_db().execute("SELECT * FROM questions").fetchall()
        prompts = [row["prompt"] for row in rows]
        assert len(prompts) == len(set(prompts)) == 180
        for row in rows:
            options = json.loads(row["options_json"])
            assert len(options) >= 2
            assert len(options) == len(set(options))
            assert row["correct_answer"] in options
            assert row["explanation"].strip()


def test_english_questions_have_local_speech_text(app):
    with app.app_context():
        rows = get_db().execute(
            "SELECT difficulty, speech_text FROM questions WHERE category='english'"
        ).fetchall()
        assert len(rows) == 45
        assert {row["difficulty"] for row in rows} == {1, 2, 3}
        assert all(row["speech_text"] and len(row["speech_text"]) <= 120 for row in rows)


def test_user_crud(app):
    with app.app_context():
        user_id = create_user("小苗")
        assert get_user(user_id)["nickname"] == "小苗"
        assert len(list_users()) == 1
        assert update_user(user_id, "小树") == 1
        assert get_user(user_id)["nickname"] == "小树"
        assert delete_user(user_id) == 1
        assert get_user(user_id) is None


def test_user_validation(app):
    with app.app_context():
        try:
            create_user("   ")
        except ValueError as exc:
            assert "1—30" in str(exc)
        else:
            raise AssertionError("empty nickname should fail")

