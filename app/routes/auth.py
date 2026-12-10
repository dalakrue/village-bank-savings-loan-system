"""Staff login. Demo only: one staff user from the environment.

The password is checked against VB_STAFF_USER / VB_STAFF_PASSWORD
in .env, never stored in git. Before real use, replace this with
hashed passwords in the database - this blueprint is the one
place to change.
"""

from functools import wraps
from pathlib import Path

from flask import Blueprint, current_app, flash, redirect, render_template, \
    request, session, url_for

auth_bp = Blueprint("auth", __name__)


def current_actor():
    """Username of the signed-in staff member, for audit rows."""
    return session.get("staff", "staff")


def current_role():
    """'staff' or 'admin' for the signed-in user."""
    return session.get("role", "staff")


def _update_env_password(new_password: str) -> bool:
    """Rewrite the VB_STAFF_PASSWORD line in the local .env file,
    if one exists next to the project (BASE_DIR/.env). Returns True
    if the file was updated. On Render there is no .env file — the
    password there is the VB_STAFF_PASSWORD environment variable
    in the Render dashboard (see docs/deploy.md), so this returns
    False and the in-memory change applies until the next deploy.
    The .env file is git-ignored and never committed."""
    env_path = Path(current_app.root_path).parent / ".env"
    if not env_path.exists():
        return False
    lines = env_path.read_text(encoding="utf-8").splitlines()
    found = False
    out = []
    for line in lines:
        if line.startswith("VB_STAFF_PASSWORD="):
            out.append(f"VB_STAFF_PASSWORD={new_password}")
            found = True
        else:
            out.append(line)
    if not found:
        out.append(f"VB_STAFF_PASSWORD={new_password}")
    env_path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return True


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("staff"):
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    """Admin only (Phase 4 roles): change password, post monthly
    interest, view the audit log. A staff login is sent back to
    the dashboard with an explanation, not a bare error page."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("staff"):
            return redirect(url_for("auth.login"))
        if session.get("role") != "admin":
            flash("Admin only — sign in as admin to do that.")
            return redirect(url_for("accounts.dashboard"))
        return view(*args, **kwargs)
    return wrapped


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = request.form.get("username", "")
        password = request.form.get("password", "")
        cfg = current_app.config
        # Two demo logins (Phase 4 roles): the staff login can do
        # the day-to-day work; the admin login can also change
        # the password, post monthly interest and view the audit
        # log. Both come from the environment (.env) — see config.
        if user == cfg["STAFF_USER"] and password == cfg["STAFF_PASSWORD"]:
            session["staff"] = user
            session["role"] = "staff"
            return redirect(url_for("accounts.dashboard"))
        if user == cfg["ADMIN_USER"] and password == cfg["ADMIN_PASSWORD"]:
            session["staff"] = user
            session["role"] = "admin"
            return redirect(url_for("accounts.dashboard"))
        flash("Wrong username or password.")
    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.pop("staff", None)
    session.pop("role", None)
    return redirect(url_for("auth.login"))


@auth_bp.route("/change-password", methods=["GET", "POST"])
@admin_required
def change_password():
    """Change the staff password. It updates the running app and,
    locally, the .env file so the new password survives a restart.
    On Render, also change VB_STAFF_PASSWORD in the dashboard —
    the .env file does not exist there (see docs/deploy.md)."""
    if request.method == "POST":
        current = request.form.get("current_password", "")
        new = request.form.get("new_password", "")
        confirm = request.form.get("confirm_password", "")
        if current != current_app.config["STAFF_PASSWORD"]:
            flash("Current password is wrong.")
        elif len(new) < 6:
            flash("New password must be at least 6 characters.")
        elif new != confirm:
            flash("New passwords do not match.")
        else:
            current_app.config["STAFF_PASSWORD"] = new
            saved = _update_env_password(new)
            from app.services.audit_service import AuditService
            AuditService(current_app.extensions["repo"]).record(
                current_actor(), "PASSWORD_CHANGED", "SYSTEM", "",
                "Staff password changed.")
            if saved:
                flash("Password changed and saved in .env.")
            else:
                flash("Password changed for this run. On Render, "
                      "also update VB_STAFF_PASSWORD in the dashboard.")
            return redirect(url_for("accounts.dashboard"))
    return render_template("change_password.html")
