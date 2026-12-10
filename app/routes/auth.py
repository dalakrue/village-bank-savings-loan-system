"""Staff login. Demo only: one staff user from the environment.

The password is checked against VB_STAFF_USER / VB_STAFF_PASSWORD
in .env, never stored in git. Before real use, replace this with
hashed passwords in the database - this blueprint is the one
place to change.
"""

from functools import wraps

from flask import Blueprint, current_app, flash, redirect, render_template, \
    request, session, url_for

auth_bp = Blueprint("auth", __name__)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("staff"):
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = request.form.get("username", "")
        password = request.form.get("password", "")
        cfg = current_app.config
        if user == cfg["STAFF_USER"] and password == cfg["STAFF_PASSWORD"]:
            session["staff"] = user
            return redirect(url_for("accounts.dashboard"))
        flash("Wrong username or password.")
    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.pop("staff", None)
    return redirect(url_for("auth.login"))
