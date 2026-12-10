"""English / Myanmar language toggle (Phase 4).

GET /lang/en or /lang/my stores the language in the login
session and sends the user back where they came from.
Only the main navigation and the dashboard stat cards are
translated (see app/i18n.py) — the toggle is honest about
that, and every other page stays in English.
"""

from flask import Blueprint, redirect, request, session, url_for

from app.i18n import SUPPORTED
from app.routes.auth import login_required

lang_bp = Blueprint("lang", __name__)


@lang_bp.route("/lang/<code>")
@login_required
def set_language(code):
    if code in SUPPORTED:
        session["lang"] = code
    back = request.referrer or url_for("accounts.dashboard")
    return redirect(back)
