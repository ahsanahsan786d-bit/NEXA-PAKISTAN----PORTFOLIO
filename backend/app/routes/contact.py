from flask import Blueprint, request, jsonify

from ..db import get_db, rows_to_list
from ..utils.validators import require_fields, validate_string, validate_email
from ..utils.security import require_auth, rate_limit
from ..utils.errors import NotFoundError
from ..utils.mailer import send_contact_notification

bp = Blueprint("contact", __name__, url_prefix="/api/contact")


@bp.post("")
def submit_message():
    client_ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown")
    rate_limit(f"contact:{client_ip}", limit=5, window_seconds=600)

    data = request.get_json(silent=True) or {}

    # Honeypot: a hidden field real users never fill in. Bots that auto-fill every
    # field will trip this and get silently accepted-but-discarded.
    if (data.get("website") or "").strip():
        return jsonify({"received": True}), 201

    require_fields(data, ["name", "email", "message"])
    name = validate_string(data.get("name"), "name", min_len=2, max_len=120)
    email = validate_email(data.get("email"))
    message = validate_string(data.get("message"), "message", min_len=5, max_len=4000)

    db = get_db()
    db.execute(
        "INSERT INTO contact_messages (name, email, message, ip_address) VALUES (?, ?, ?, ?)",
        (name, email, message, client_ip),
    )
    db.commit()

    # Best-effort — the message is already safely stored even if this fails.
    send_contact_notification(name, email, message)

    return jsonify({"received": True, "message": "Thanks — your message has been sent."}), 201


@bp.get("")
@require_auth
def list_messages():
    db = get_db()
    rows = db.execute("SELECT * FROM contact_messages ORDER BY created_at DESC").fetchall()
    return jsonify(rows_to_list(rows))


@bp.patch("/<int:message_id>/read")
@require_auth
def mark_read(message_id):
    db = get_db()
    existing = db.execute("SELECT id FROM contact_messages WHERE id = ?", (message_id,)).fetchone()
    if not existing:
        raise NotFoundError("Message not found.")
    db.execute("UPDATE contact_messages SET is_read = 1 WHERE id = ?", (message_id,))
    db.commit()
    return jsonify({"id": message_id, "is_read": True})


@bp.delete("/<int:message_id>")
@require_auth
def delete_message(message_id):
    db = get_db()
    existing = db.execute("SELECT id FROM contact_messages WHERE id = ?", (message_id,)).fetchone()
    if not existing:
        raise NotFoundError("Message not found.")
    db.execute("DELETE FROM contact_messages WHERE id = ?", (message_id,))
    db.commit()
    return jsonify({"deleted": True, "id": message_id})
