from flask import Blueprint, request, jsonify

from ..db import get_db, rows_to_list
from ..utils.validators import require_fields, validate_string, validate_int
from ..utils.security import require_auth
from ..utils.errors import NotFoundError

bp = Blueprint("skills", __name__, url_prefix="/api/skills")


@bp.get("")
def list_skills():
    db = get_db()
    rows = db.execute(
        "SELECT * FROM skills ORDER BY category ASC, display_order ASC, id ASC"
    ).fetchall()
    grouped = {}
    for r in rows_to_list(rows):
        grouped.setdefault(r["category"], []).append(r)
    return jsonify({"categories": grouped, "flat": rows_to_list(rows)})


@bp.post("")
@require_auth
def create_skill():
    data = request.get_json(silent=True) or {}
    require_fields(data, ["category", "name", "proficiency"])
    fields = {
        "category": validate_string(data.get("category"), "category", max_len=100),
        "name": validate_string(data.get("name"), "name", max_len=100),
        "proficiency": validate_int(data.get("proficiency"), "proficiency", min_val=0, max_val=100),
        "display_order": validate_int(data.get("display_order", 0), "display_order", required=False, default=0),
    }
    db = get_db()
    db.execute(
        "INSERT INTO skills (category, name, proficiency, display_order) VALUES (:category, :name, :proficiency, :display_order)",
        fields,
    )
    db.commit()
    new_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
    row = db.execute("SELECT * FROM skills WHERE id = ?", (new_id,)).fetchone()
    return jsonify(dict(row)), 201


@bp.put("/<int:skill_id>")
@require_auth
def update_skill(skill_id):
    db = get_db()
    existing = db.execute("SELECT * FROM skills WHERE id = ?", (skill_id,)).fetchone()
    if not existing:
        raise NotFoundError("Skill not found.")
    data = request.get_json(silent=True) or {}
    fields = {
        "category": validate_string(data.get("category", existing["category"]), "category", max_len=100),
        "name": validate_string(data.get("name", existing["name"]), "name", max_len=100),
        "proficiency": validate_int(data.get("proficiency", existing["proficiency"]), "proficiency", min_val=0, max_val=100),
        "display_order": validate_int(data.get("display_order", existing["display_order"]), "display_order", required=False, default=0),
        "id": skill_id,
    }
    db.execute(
        """UPDATE skills SET category=:category, name=:name, proficiency=:proficiency,
           display_order=:display_order, updated_at=datetime('now') WHERE id=:id""",
        fields,
    )
    db.commit()
    row = db.execute("SELECT * FROM skills WHERE id = ?", (skill_id,)).fetchone()
    return jsonify(dict(row))


@bp.delete("/<int:skill_id>")
@require_auth
def delete_skill(skill_id):
    db = get_db()
    existing = db.execute("SELECT id FROM skills WHERE id = ?", (skill_id,)).fetchone()
    if not existing:
        raise NotFoundError("Skill not found.")
    db.execute("DELETE FROM skills WHERE id = ?", (skill_id,))
    db.commit()
    return jsonify({"deleted": True, "id": skill_id})
