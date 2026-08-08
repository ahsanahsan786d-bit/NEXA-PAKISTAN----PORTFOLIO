from flask import Blueprint, request, jsonify, g

from ..db import get_db, row_to_dict
from ..utils.validators import require_fields, validate_email, validate_string
from ..utils.security import verify_password, hash_password, issue_token, require_auth, rate_limit
from ..utils.errors import AuthError, ValidationError

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@bp.post("/login")
def login():
    # Rate-limit by client IP to blunt brute-force attempts against the admin account.
    client_ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown")
    rate_limit(f"login:{client_ip}", limit=8, window_seconds=300)

    data = request.get_json(silent=True) or {}
    require_fields(data, ["email", "password"])
    email = validate_email(data.get("email"))
    password = validate_string(data.get("password"), "password", min_len=1, max_len=256)

    db = get_db()
    user = row_to_dict(db.execute(
        "SELECT * FROM admin_users WHERE email = ?", (email,)
    ).fetchone())

    if not user or not verify_password(password, user["password_hash"]):
        raise AuthError("Invalid email or password.")

    token = issue_token(user["id"], user["email"])
    return jsonify({
        "token": token,
        "user": {"id": user["id"], "email": user["email"], "name": user["name"]},
    })


@bp.get("/me")
@require_auth
def me():
    return jsonify({"user": g.current_user})


@bp.patch("/password")
@require_auth
def change_password():
    data = request.get_json(silent=True) or {}
    require_fields(data, ["current_password", "new_password"])
    current_password = validate_string(data.get("current_password"), "current_password", min_len=1, max_len=256)
    new_password = validate_string(data.get("new_password"), "new_password", min_len=8, max_len=256)

    if current_password == new_password:
        raise ValidationError("New password must be different from the current password.")

    db = get_db()
    user = row_to_dict(db.execute(
        "SELECT * FROM admin_users WHERE id = ?", (g.current_user["id"],)
    ).fetchone())
    if not user or not verify_password(current_password, user["password_hash"]):
        raise AuthError("Current password is incorrect.")

    db.execute(
        "UPDATE admin_users SET password_hash = ? WHERE id = ?",
        (hash_password(new_password), user["id"]),
    )
    db.commit()
    return jsonify({"changed": True, "message": "Password updated. Use it next time you log in."})
