from functools import wraps

from flask import flash, redirect, session, url_for

from database.models import get_user


def active_user_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user_id = session.get("user_id")
        if not user_id or not get_user(user_id):
            session.pop("user_id", None)
            flash("请先创建或选择学习者档案。", "warning")
            return redirect(url_for("main.profiles"))
        return view(*args, **kwargs)

    return wrapped

