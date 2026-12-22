from flask import Blueprint, abort, render_template, request, session

from database.db import get_db
from database.models import CATEGORIES
from routes.helpers import active_user_required


records_bp = Blueprint("records", __name__, url_prefix="/records")


@records_bp.route("/")
@active_user_required
def index():
    category = request.args.get("category", "")
    date = request.args.get("date", "")
    sql = "SELECT * FROM learning_records WHERE user_id=?"
    params = [session["user_id"]]
    if category in CATEGORIES:
        sql += " AND category=?"
        params.append(category)
    if date:
        sql += " AND date(answered_at)=date(?)"
        params.append(date)
    sql += " ORDER BY id DESC"
    records = get_db().execute(sql, params).fetchall()
    return render_template(
        "records.html", records=records, categories=CATEGORIES,
        selected_category=category, selected_date=date,
    )


@records_bp.route("/<int:record_id>")
@active_user_required
def detail(record_id):
    record = get_db().execute(
        "SELECT * FROM learning_records WHERE id=? AND user_id=?",
        (record_id, session["user_id"]),
    ).fetchone()
    if not record:
        abort(404)
    return render_template("record_detail.html", record=record, categories=CATEGORIES)

