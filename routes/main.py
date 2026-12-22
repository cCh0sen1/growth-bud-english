from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from database.models import create_user, delete_user, get_user, list_users, update_user
from database.models import CATEGORIES
from services.learning_service import pending_reviews
from services.statistics_service import get_user_statistics


main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    users = list_users()
    user = get_user(session.get("user_id")) if session.get("user_id") else None
    stats = get_user_statistics(user["id"]) if user else None
    return render_template("index.html", users=users, user=user, stats=stats,
                           categories=CATEGORIES, due=len(pending_reviews(user["id"])) if user else 0)


@main_bp.route("/profiles")
def profiles():
    return render_template("profiles.html", users=list_users())


@main_bp.post("/profiles/create")
def profile_create():
    try:
        user_id = create_user(request.form.get("nickname"))
    except ValueError as exc:
        flash(str(exc), "error")
    else:
        session.pop("rounds", None)
        session.pop("learning_decision", None)
        session["user_id"] = user_id
        flash("学习者档案已创建。", "success")
    return redirect(url_for("main.profiles"))


@main_bp.post("/profiles/<int:user_id>/select")
def profile_select(user_id):
    if not get_user(user_id):
        flash("学习者档案不存在。", "error")
    else:
        session.pop("rounds", None)
        session.pop("learning_decision", None)
        session["user_id"] = user_id
        flash("已切换学习者。", "success")
    return redirect(url_for("main.index"))


@main_bp.post("/profiles/<int:user_id>/update")
def profile_update(user_id):
    try:
        if not update_user(user_id, request.form.get("nickname")):
            flash("学习者档案不存在。", "error")
        else:
            flash("昵称已更新。", "success")
    except ValueError as exc:
        flash(str(exc), "error")
    return redirect(url_for("main.profiles"))


@main_bp.post("/profiles/<int:user_id>/delete")
def profile_delete(user_id):
    if delete_user(user_id):
        if session.get("user_id") == user_id:
            session.pop("user_id", None)
            session.pop("learning_decision", None)
        flash("学习者档案及其本地学习数据已删除。", "success")
    else:
        flash("学习者档案不存在。", "error")
    return redirect(url_for("main.profiles"))


@main_bp.route("/about")
def about():
    return render_template("about.html")

