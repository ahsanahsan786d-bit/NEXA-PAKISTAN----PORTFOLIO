from flask import Blueprint, request, jsonify

from ..db import get_db, row_to_dict
from ..utils.validators import validate_string, validate_email, validate_url, validate_int, validate_bool
from ..utils.security import require_auth
from ..utils.errors import NotFoundError

bp = Blueprint("profile", __name__, url_prefix="/api/profile")


@bp.get("")
def get_profile():
    db = get_db()
    row = row_to_dict(db.execute("SELECT * FROM profile WHERE id = 1").fetchone())
    if not row:
        raise NotFoundError("Profile has not been set up yet.")
    row["available_for_work"] = bool(row["available_for_work"])
    return jsonify(row)


@bp.put("")
@require_auth
def update_profile():
    data = request.get_json(silent=True) or {}
    db = get_db()
    existing = row_to_dict(db.execute("SELECT * FROM profile WHERE id = 1").fetchone())

    fields = {
        "full_name": validate_string(data.get("full_name", existing["full_name"] if existing else None), "full_name", max_len=200),
        "role_title": validate_string(data.get("role_title", existing["role_title"] if existing else None), "role_title", max_len=200),
        "tagline": validate_string(data.get("tagline", existing.get("tagline") if existing else None), "tagline", required=False, max_len=300),
        "bio": validate_string(data.get("bio", existing.get("bio") if existing else None), "bio", required=False, max_len=5000),
        "location": validate_string(data.get("location", existing.get("location") if existing else None), "location", required=False, max_len=200),
        "email": validate_email(data.get("email", existing.get("email") if existing else None)) if data.get("email", existing.get("email") if existing else None) else None,
        "linkedin_url": validate_url(data.get("linkedin_url", existing.get("linkedin_url") if existing else None), "linkedin_url", required=False),
        "github_url": validate_url(data.get("github_url", existing.get("github_url") if existing else None), "github_url", required=False),
        "avatar_url": data.get("avatar_url", existing.get("avatar_url") if existing else None),
        "resume_url": data.get("resume_url", existing.get("resume_url") if existing else None),
        "years_experience": validate_int(data.get("years_experience", existing.get("years_experience") if existing else 0), "years_experience", min_val=0, max_val=80, required=False, default=0),
        "available_for_work": 1 if validate_bool(data.get("available_for_work", existing.get("available_for_work") if existing else True), default=True) else 0,
    }

    db.execute(
        """
        INSERT INTO profile (id, full_name, role_title, tagline, bio, location, email,
                              linkedin_url, github_url, avatar_url, resume_url, years_experience,
                              available_for_work, updated_at)
        VALUES (1, :full_name, :role_title, :tagline, :bio, :location, :email,
                :linkedin_url, :github_url, :avatar_url, :resume_url, :years_experience,
                :available_for_work, datetime('now'))
        ON CONFLICT(id) DO UPDATE SET
            full_name=excluded.full_name, role_title=excluded.role_title, tagline=excluded.tagline,
            bio=excluded.bio, location=excluded.location, email=excluded.email,
            linkedin_url=excluded.linkedin_url, github_url=excluded.github_url,
            avatar_url=excluded.avatar_url, resume_url=excluded.resume_url,
            years_experience=excluded.years_experience,
            available_for_work=excluded.available_for_work, updated_at=datetime('now')
        """,
        fields,
    )
    db.commit()
    row = row_to_dict(db.execute("SELECT * FROM profile WHERE id = 1").fetchone())
    row["available_for_work"] = bool(row["available_for_work"])
    return jsonify(row)
