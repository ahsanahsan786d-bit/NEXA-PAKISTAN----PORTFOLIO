from flask import Blueprint, request, jsonify

from ..db import get_db
from ..utils.validators import require_fields, validate_string, validate_url, validate_int
from ..utils.security import require_auth
from ..utils.errors import NotFoundError

bp = Blueprint("certificates", __name__, url_prefix="/api/certificates")


def _serialize(row):
    d = dict(row)
    d["pillars"] = [p.strip() for p in (d["pillars"] or "").split(",") if p.strip()]
    return d


@bp.get("")
def list_certificates():
    db = get_db()
    rows = db.execute("SELECT * FROM certificates ORDER BY display_order ASC, id ASC").fetchall()
    return jsonify([_serialize(r) for r in rows])


def _payload(data, existing=None):
    e = existing or {}
    pillars = data.get("pillars", e.get("pillars"))
    if isinstance(pillars, list):
        pillars = ", ".join(str(p).strip() for p in pillars if str(p).strip())
    return {
        "title": validate_string(data.get("title", e.get("title")), "title", max_len=200),
        "issuer": validate_string(data.get("issuer", e.get("issuer")), "issuer", max_len=200),
        "description": validate_string(data.get("description", e.get("description")), "description", required=False, max_len=3000),
        "cert_number": validate_string(data.get("cert_number", e.get("cert_number")), "cert_number", required=False, max_len=100),
        "issue_date": data.get("issue_date", e.get("issue_date")),
        "security_code": validate_string(data.get("security_code", e.get("security_code")), "security_code", required=False, max_len=100),
        "verify_url": data.get("verify_url", e.get("verify_url")),
        "pillars": pillars,
        "image_url": data.get("image_url", e.get("image_url")),
        "display_order": validate_int(data.get("display_order", e.get("display_order", 0)), "display_order", required=False, default=0),
    }


@bp.post("")
@require_auth
def create_certificate():
    data = request.get_json(silent=True) or {}
    require_fields(data, ["title", "issuer"])
    fields = _payload(data)
    db = get_db()
    cols = ", ".join(fields.keys())
    ph = ", ".join(f":{k}" for k in fields.keys())
    db.execute(f"INSERT INTO certificates ({cols}) VALUES ({ph})", fields)
    db.commit()
    new_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
    row = db.execute("SELECT * FROM certificates WHERE id = ?", (new_id,)).fetchone()
    return jsonify(_serialize(row)), 201


@bp.put("/<int:cert_id>")
@require_auth
def update_certificate(cert_id):
    db = get_db()
    existing = db.execute("SELECT * FROM certificates WHERE id = ?", (cert_id,)).fetchone()
    if not existing:
        raise NotFoundError("Certificate not found.")
    data = request.get_json(silent=True) or {}
    fields = _payload(data, dict(existing))
    fields["id"] = cert_id
    set_clause = ", ".join(f"{k} = :{k}" for k in fields if k != "id")
    db.execute(f"UPDATE certificates SET {set_clause}, updated_at = datetime('now') WHERE id = :id", fields)
    db.commit()
    row = db.execute("SELECT * FROM certificates WHERE id = ?", (cert_id,)).fetchone()
    return jsonify(_serialize(row))


@bp.delete("/<int:cert_id>")
@require_auth
def delete_certificate(cert_id):
    db = get_db()
    existing = db.execute("SELECT id FROM certificates WHERE id = ?", (cert_id,)).fetchone()
    if not existing:
        raise NotFoundError("Certificate not found.")
    db.execute("DELETE FROM certificates WHERE id = ?", (cert_id,))
    db.commit()
    return jsonify({"deleted": True, "id": cert_id})
