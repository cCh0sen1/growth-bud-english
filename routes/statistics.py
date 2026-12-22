from flask import Blueprint, render_template, session

from database.db import get_db
from database.models import CATEGORIES
from routes.helpers import active_user_required
from services.statistics_service import get_user_statistics


statistics_bp = Blueprint("statistics", __name__, url_prefix="/statistics")


@statistics_bp.route("/")
@active_user_required
def index():
    stats = get_user_statistics(session["user_id"])
    trend = get_db().execute(
        """SELECT id, difficulty, is_correct, answered_at FROM learning_records
           WHERE user_id=? ORDER BY id DESC LIMIT 30""",
        (session["user_id"],),
    ).fetchall()[::-1]
    return render_template("statistics.html", stats=stats, trend=[dict(row) for row in trend])


@statistics_bp.route("/algorithm")
@active_user_required
def algorithm():
    db = get_db()
    q_values = db.execute(
        """SELECT * FROM q_values WHERE user_id=?
           ORDER BY category, mastery, difficulty, action""",
        (session["user_id"],),
    ).fetchall()
    changes = db.execute(
        """SELECT * FROM learning_records WHERE user_id=? ORDER BY id DESC LIMIT 20""",
        (session["user_id"],),
    ).fetchall()
    return render_template(
        "algorithm.html", q_values=q_values, changes=changes, categories=CATEGORIES
    )

