import random
import secrets

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from database.db import get_db
from database.models import CATEGORIES, DIFFICULTY_INFO, get_user, question_from_row
from routes.helpers import active_user_required
from services.learning_service import pending_reviews, prepare_question, submit_answer


learning_bp = Blueprint("learning", __name__, url_prefix="/learn")


@learning_bp.route("/")
@active_user_required
def center():
    rows = get_db().execute(
        """SELECT category, difficulty, COUNT(*) count FROM questions
           WHERE active=1 GROUP BY category, difficulty"""
    ).fetchall()
    counts = {
        category: {difficulty: 0 for difficulty in (1, 2, 3)}
        for category in CATEGORIES
    }
    for row in rows:
        counts[row["category"]][row["difficulty"]] = row["count"]
    return render_template(
        "learning_center.html", categories=CATEGORIES, question_counts=counts,
        difficulty_info=DIFFICULTY_INFO, due=len(pending_reviews(session["user_id"])),
    )


@learning_bp.route("/<category>")
@active_user_required
def question(category):
    if category not in CATEGORIES:
        flash("未知学习类别。", "error")
        return redirect(url_for("learning.center"))
    decision = session.get("learning_decision")
    question_data = None
    if (decision and decision.get("category") == category
            and decision.get("owner") == session["user_id"]):
        question_data = question_from_row(
            get_db().execute(
                "SELECT * FROM questions WHERE id=? AND active=1",
                (decision.get("question_id"),),
            ).fetchone()
        )
    if question_data is None:
        session.pop("learning_decision", None)
        try:
            question_data, decision = prepare_question(session["user_id"], category)
        except LookupError as exc:
            flash(str(exc), "warning")
            return redirect(url_for("learning.center"))
        decision["token"] = secrets.token_hex(12)
        session["learning_decision"] = decision
    random.Random(decision["token"]).shuffle(question_data["options"])
    return render_template(
        "question.html", question=question_data, decision=decision, progress=session.get("rounds", {}).get(category, []),
        category_name=CATEGORIES[category], user=get_user(session["user_id"]),
        difficulty_info=DIFFICULTY_INFO,
    )


@learning_bp.post("/answer")
@active_user_required
def answer():
    decision = session.get("learning_decision")
    if (not decision or decision.get("owner") != session["user_id"]
            or request.form.get("token") != decision.get("token")):
        flash("本题已提交或答题会话已过期，请重新开始。", "warning")
        return redirect(url_for("learning.center"))
    try:
        result = submit_answer(session["user_id"], decision, request.form.get("answer"))
    except (ValueError, LookupError) as exc:
        flash(str(exc), "error")
        return redirect(url_for("learning.question", category=decision["category"]))
    session.pop("learning_decision", None)
    rounds = session.get("rounds", {})
    progress = rounds.get(decision["category"], []) + [result["is_correct"]]
    rounds[decision["category"]] = progress if len(progress) < 5 else []
    session["rounds"] = rounds
    return render_template(
        "feedback.html", result=result, decision=decision, progress=progress,
        due=len(pending_reviews(session["user_id"])),
        category_name=CATEGORIES[decision["category"]],
    )


@learning_bp.route("/review", methods=["GET", "POST"])
@active_user_required
def review():
    rows = pending_reviews(session["user_id"])
    if request.args.get("subject") == "english":
        rows = [row for row in rows if row["category"] == "english"]
    if not rows:
        return render_template("review.html", remaining=0)
    item = question_from_row(rows[0])
    if request.method == "POST":
        answer = request.form.get("answer")
        if request.form.get("attempt", type=int) != item["attempt"] or answer not in item["options"]:
            flash("这道题已更新，请重新选择。", "warning")
            return redirect(request.full_path)
        correct = answer == item["correct_answer"]
        if correct:
            db = get_db()
            db.execute("INSERT OR IGNORE INTO reviewed(record_id) VALUES (?)", (item["attempt"],))
            db.commit()
        return render_template("review.html", question=item, correct=correct,
                               remaining=len(rows)-int(correct))
    random.Random(item["attempt"]).shuffle(item["options"])
    return render_template("question.html", question=item, review=True, remaining=len(rows),
                           category_name=CATEGORIES[item["category"]])


@learning_bp.get("/english/studio")
@active_user_required
def studio():
    return render_template("studio.html", learner=get_user(session["user_id"]),
                           english_due=sum(row["category"] == "english" for row in pending_reviews(session["user_id"])))

