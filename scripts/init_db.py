from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import create_app
from database.db import get_db, init_db
from database.seed import seed_questions


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        init_db()
        seed_questions()
        total = get_db().execute("SELECT COUNT(*) FROM questions").fetchone()[0]
    print(f"数据库初始化完成；当前共有 {total} 道题目。")

