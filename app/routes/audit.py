"""Admin screen: the audit log (Phase 4).

Who did what, when — every deposit, withdrawal, loan,
repayment, customer edit, password change and interest
posting, newest first, with filters. Admin only: staff
cannot read the audit trail of their own work.
"""

from flask import Blueprint, current_app, render_template, request

from app.routes.auth import admin_required
from app.services.audit_service import ACTIONS, AuditService

audit_bp = Blueprint("audit", __name__)


def _audit():
    return AuditService(current_app.extensions["repo"])


@audit_bp.route("/audit")
@admin_required
def audit_list():
    action = request.args.get("action", "").strip() or None
    actor = request.args.get("actor", "").strip() or None
    date_from = request.args.get("from", "").strip() or None
    date_to = request.args.get("to", "").strip() or None
    if action not in ACTIONS:
        action = None
    entries = _audit().recent(limit=200, action=action, actor=actor,
                              date_from=date_from, date_to=date_to)
    actors = sorted({e.actor for e in
                     _audit().recent(limit=500) if e.actor})
    return render_template("audit/list.html", entries=entries,
                           actions=ACTIONS, action=action, actor=actor,
                           actors=actors, date_from=date_from,
                           date_to=date_to)
