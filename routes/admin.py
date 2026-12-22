import json

from flask import Blueprint, flash, redirect, render_template, request, url_for

from database.db import get_db
from database.models import CATEGORIES, question_from_row


admin_bp = Blueprint("admin", __name__, url_prefix="/questions")


def parse_question_form():
    category = request.form.get("category")
    try:
        difficulty = int(request.form.get("difficulty", ""))
    except ValueError as exc:
        raise ValueError("难度必须是 1—3 的整数") from exc
    prompt = (request.form.get("prompt") or "").strip()
    options = [item.strip() for item in (request.form.get("options") or "").splitlines() if item.strip()]
    answer = (request.form.get("correct_answer") or "").strip()
    explanation = (request.form.get("explanation") or "").strip()
    speech_text = (request.form.get("speech_text") or "").strip() or None
    if category not in CATEGORIES or difficulty not in (1, 2, 3):
        raise ValueError("类别或难度无效")
    if not prompt or len(options) < 2 or answer not in options or not explanation:
        raise ValueError("请填写题干、至少两个选项、选项中的正确答案和解析")
    if speech_text and len(speech_text) > 120:
        raise ValueError("发音文本不能超过 120 个字符")
    return (
        category, difficulty, prompt, json.dumps(options, ensure_ascii=False),
        answer, explanation, speech_text,
    )


@admin_bp.route("/")
def index():
    category = request.args.get("category", "")
    sql = "SELECT * FROM questions"
    params = []
    if category in CATEGORIES:
        sql += " WHERE category=?"
        params.append(category)
    sql += " ORDER BY category, difficulty, id"
    questions = [question_from_row(row) for row in get_db().execute(sql, params).fetchall()]
    return render_template("questions.html", questions=questions, categories=CATEGORIES, selected_category=category)


@admin_bp.route("/new", methods=("GET", "POST"))
def create():
    if request.method == "POST":
        try:
            values = parse_question_form()
        except ValueError as exc:
            flash(str(exc), "error")
        else:
            db = get_db()
            db.execute(
                """INSERT INTO questions
                   (category, difficulty, prompt, options_json, correct_answer,
                    explanation, speech_text)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                values,
            )
            db.commit()
            flash("题目已新增。", "success")
            return redirect(url_for("admin.index"))
    return render_template("question_form.html", question=None, categories=CATEGORIES)


@admin_bp.route("/<int:question_id>/edit", methods=("GET", "POST"))
def edit(question_id):
    db = get_db()
    row = db.execute("SELECT * FROM questions WHERE id=?", (question_id,)).fetchone()
    if not row:
        return ("题目不存在", 404)
    if request.method == "POST":
        try:
            values = parse_question_form()
        except ValueError as exc:
            flash(str(exc), "error")
        else:
            moving_bucket = values[0] != row["category"] or values[1] != row["difficulty"]
            source_count = db.execute(
                "SELECT COUNT(*) FROM questions WHERE category=? AND difficulty=? AND active=1",
                (row["category"], row["difficulty"]),
            ).fetchone()[0]
            if moving_bucket and row["active"] and source_count <= 5:
                flash("每个类别每级至少需要保留 5 道题，不能移动这道题。", "error")
                return render_template(
                    "question_form.html",
                    question=question_from_row(row),
                    categories=CATEGORIES,
                )
            db.execute(
                """UPDATE questions SET category=?, difficulty=?, prompt=?, options_json=?,
                   correct_answer=?, explanation=?, speech_text=?,
                   updated_at=CURRENT_TIMESTAMP WHERE id=?""",
                (*values, question_id),
            )
            db.commit()
            flash("题目已更新。", "success")
            return redirect(url_for("admin.index"))
    return render_template("question_form.html", question=question_from_row(row), categories=CATEGORIES)


@admin_bp.post("/<int:question_id>/delete")
def delete(question_id):
    db = get_db()
    question = db.execute("SELECT * FROM questions WHERE id=?", (question_id,)).fetchone()
    if not question:
        flash("题目不存在。", "error")
        return redirect(url_for("admin.index"))
    bucket_count = db.execute(
        "SELECT COUNT(*) FROM questions WHERE category=? AND difficulty=? AND active=1",
        (question["category"], question["difficulty"]),
    ).fetchone()[0]
    if question["active"] and bucket_count <= 5:
        flash("每个类别每级至少需要保留 5 道题，不能继续删除。", "error")
        return redirect(url_for("admin.index"))
    cursor = db.execute("DELETE FROM questions WHERE id=?", (question_id,))
    db.commit()
    flash("题目已删除；历史记录中的题目快照仍然保留。" if cursor.rowcount else "题目不存在。", "success")
    return redirect(url_for("admin.index"))
