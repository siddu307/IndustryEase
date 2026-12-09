"""Recipient-only in-app notifications."""

from flask import Blueprint, g, jsonify, redirect, render_template, request, url_for

from auth import login_required
from database import get_db
from portal_data import Problem, write

bp = Blueprint("notifications", __name__)


def unread_count():
    if not g.user:
        return 0
    return get_db().execute(
        "SELECT count(*) FROM notifications WHERE user_id=? AND is_read=0", (g.user["user_id"],)
    ).fetchone()[0]


@bp.app_context_processor
def template_notifications():
    return {"unread_count": unread_count}


@bp.get("/api/notifications")
@bp.get("/notifications")
@login_required()
def inbox():
    records = [dict(row) for row in get_db().execute(
        """SELECT notification_id, application_id, message, created_at, is_read
           FROM notifications WHERE user_id=? ORDER BY created_at DESC, rowid DESC""", (g.user["user_id"],)
    )]
    if request.path.startswith("/api/"):
        return jsonify(notifications=records, unread=sum(not row["is_read"] for row in records))
    return render_template("notifications.html", records=records)


@bp.post("/api/notifications/<notification_id>/read")
@bp.post("/notifications/<notification_id>/read")
@login_required()
def mark_read(notification_id):
    db = get_db()
    with write(db):
        result = db.execute(
            "UPDATE notifications SET is_read=1 WHERE notification_id=? AND user_id=?",
            (notification_id, g.user["user_id"]),
        )
        if not result.rowcount:
            raise Problem("Notification not found.", 404)
    if request.path.startswith("/api/"):
        return jsonify(id=notification_id, read=True)
    return redirect(url_for("notifications.inbox"), code=303)
