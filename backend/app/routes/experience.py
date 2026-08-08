from flask import Blueprint, request, jsonify

from ..db import get_db, rows_to_list
from ..utils.validators import require_fields, validate_string, validate_int, validate_bool
from ..utils.security import require_auth
from ..utils.errors import NotFoundError

bp = Blueprint("experience", __name__, url_prefix="/api/experience")


def _serialize(row):
    d = dict(row)
    d["is_placeholder"] = bool(d["is_placeholder"])
    d["highlights"] = [h.strip() for h in (d["highlights"] or "").split("\n") if h.strip()]
    return d


@bp.get("")
def list_experience():
    db = get_db()
    rows = db.execute("SELECT * FROM experience ORDER BY display_order ASC, id ASC").fetchall()
    return jsonify([_serialize(r) for r in rows])


def _payload(data, existing=None):
    e = existing or {}
    highlights = data.get("highlights", e.get("highlights"))
    if isinstance(highlights, list):
        highlights = "\n".join(str(h).strip() for h in highlights if str(h).strip())
    return {
        "title": validate_string(data.get("title", e.get("title")), "title", max_len=200),
        "organization": validate_string(data.get("organization", e.get("organization")), "organization", max_len=200),
        "date_label": validate_string(data.get("date_label", e.get("date_label")), "date_label", max_len=100),
        "start_date": data.get("start_date", e.get("start_date")),
        "end_date": data.get("end_date", e.get("end_date")),
        "highlights": highlights,
        "is_placeholder": 1 if validate_bool(data.get("is_placeholder", e.get("is_placeholder", False))) else 0,
        "display_order": validate_int(data.get("display_order", e.get("display_order", 0)), "display_order", required=False, default=0),
    }


@bp.post("")
@require_auth
def create_experience():
    data = request.get_json(silent=True) or {}
    require_fields(data, ["title", "organization", "date_label"])
    fields = _payload(data)
    db = get_db()
    cols = ", ".join(fields.keys())
    ph = ", ".join(f":{k}" for k in fields.keys())
    db.execute(f"INSERT INTO experience ({cols}) VALUES ({ph})", fields)
    db.commit()
    new_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
    row = db.execute("SELECT * FROM experience WHERE id = ?", (new_id,)).fetchone()
    return jsonify(_serialize(row)), 201


@bp.put("/<int:item_id>")
@require_auth
def update_experience(item_id):
    db = get_db()
    existing = db.execute("SELECT * FROM experience WHERE id = ?", (item_id,)).fetchone()
    if not existing:
        raise NotFoundError("Experience entry not found.")
    data = request.get_json(silent=True) or {}
    fields = _payload(data, dict(existing))
    fields["id"] = item_id
    set_clause = ", ".join(f"{k} = :{k}" for k in fields if k != "id")
    db.execute(f"UPDATE experience SET {set_clause}, updated_at = datetime('now') WHERE id = :id", fields)
    db.commit()
    row = db.execute("SELECT * FROM experience WHERE id = ?", (item_id,)).fetchone()
    return jsonify(_serialize(row))


@bp.delete("/<int:item_id>")
@require_auth
def delete_experience(item_id):
    db = get_db()
    existing = db.execute("SELECT id FROM experience WHERE id = ?", (item_id,)).fetchone()
    if not existing:
        raise NotFoundError("Experience entry not found.")
    db.execute("DELETE FROM experience WHERE id = ?", (item_id,))
    db.commit()
    return jsonify({"deleted": True, "id": item_id})
