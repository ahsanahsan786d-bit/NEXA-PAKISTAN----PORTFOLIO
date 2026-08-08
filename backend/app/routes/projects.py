from flask import Blueprint, request, jsonify

from ..db import get_db, row_to_dict, rows_to_list
from ..utils.validators import require_fields, validate_string, validate_url, validate_int, validate_bool, slugify
from ..utils.security import require_auth, is_authenticated_admin
from ..utils.errors import NotFoundError, ConflictError

bp = Blueprint("projects", __name__, url_prefix="/api/projects")


def _serialize(row):
    d = dict(row)
    d["featured"] = bool(d["featured"])
    d["is_published"] = bool(d["is_published"])
    d["tech_stack"] = [t.strip() for t in (d["tech_stack"] or "").split(",") if t.strip()]
    d["features"] = [f.strip() for f in (d["features"] or "").split("\n") if f.strip()]
    return d


@bp.get("")
def list_projects():
    db = get_db()
    category = request.args.get("category")
    show_drafts = is_authenticated_admin()

    query = "SELECT * FROM projects"
    conditions = []
    params = []
    if not show_drafts:
        conditions.append("is_published = 1")
    if category and category.lower() != "all":
        conditions.append("category = ?")
        params.append(category)
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY display_order ASC, created_at DESC"
    rows = db.execute(query, params).fetchall()
    return jsonify([_serialize(r) for r in rows])


@bp.get("/<slug>")
def get_project(slug):
    db = get_db()
    row = db.execute("SELECT * FROM projects WHERE slug = ?", (slug,)).fetchone()
    if not row:
        raise NotFoundError("Project not found.")
    if not row["is_published"] and not is_authenticated_admin():
        raise NotFoundError("Project not found.")
    return jsonify(_serialize(row))


def _validate_payload(data, partial=False):
    def include(key):
        return not partial or key in data

    out = {}
    if not partial or "title" in data:
        out["title"] = validate_string(data.get("title"), "title", max_len=200)
    if not partial or "summary" in data:
        out["summary"] = validate_string(data.get("summary"), "summary", max_len=500)
    out["problem"] = validate_string(data.get("problem"), "problem", required=False, max_len=3000) if include("problem") else None
    out["solution"] = validate_string(data.get("solution"), "solution", required=False, max_len=3000) if include("solution") else None
    out["architecture"] = validate_string(data.get("architecture"), "architecture", required=False, max_len=3000) if include("architecture") else None
    out["challenges"] = validate_string(data.get("challenges"), "challenges", required=False, max_len=3000) if include("challenges") else None
    out["results"] = validate_string(data.get("results"), "results", required=False, max_len=3000) if include("results") else None
    if include("category"):
        out["category"] = validate_string(data.get("category", "Web App"), "category", required=False, max_len=60) or "Web App"
    out["live_url"] = validate_url(data.get("live_url"), "live_url", required=False)
    out["github_url"] = validate_url(data.get("github_url"), "github_url", required=False)
    out["image_url"] = data.get("image_url")
    if include("featured"):
        out["featured"] = 1 if validate_bool(data.get("featured"), default=False) else 0
    if include("is_published"):
        out["is_published"] = 1 if validate_bool(data.get("is_published"), default=True) else 0
    if include("display_order"):
        out["display_order"] = validate_int(data.get("display_order", 0), "display_order", required=False, default=0)

    features = data.get("features")
    if isinstance(features, list):
        out["features"] = "\n".join(str(f).strip() for f in features if str(f).strip())
    elif features is not None:
        out["features"] = validate_string(features, "features", required=False, max_len=3000)

    tech_stack = data.get("tech_stack")
    if isinstance(tech_stack, list):
        out["tech_stack"] = ", ".join(str(t).strip() for t in tech_stack if str(t).strip())
    elif tech_stack is not None:
        out["tech_stack"] = validate_string(tech_stack, "tech_stack", required=False, max_len=500)
    return out


@bp.post("")
@require_auth
def create_project():
    data = request.get_json(silent=True) or {}
    require_fields(data, ["title", "summary"])
    fields = _validate_payload(data)

    slug = slugify(data.get("slug") or fields["title"])
    db = get_db()
    exists = db.execute("SELECT 1 FROM projects WHERE slug = ?", (slug,)).fetchone()
    if exists:
        raise ConflictError("A project with this slug already exists.")

    fields["slug"] = slug
    columns = ", ".join(fields.keys())
    placeholders = ", ".join(f":{k}" for k in fields.keys())
    db.execute(f"INSERT INTO projects ({columns}) VALUES ({placeholders})", fields)
    db.commit()
    row = db.execute("SELECT * FROM projects WHERE slug = ?", (slug,)).fetchone()
    return jsonify(_serialize(row)), 201


@bp.put("/<int:project_id>")
@require_auth
def update_project(project_id):
    db = get_db()
    existing = db.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not existing:
        raise NotFoundError("Project not found.")

    data = request.get_json(silent=True) or {}
    fields = _validate_payload(data, partial=True)
    fields = {k: v for k, v in fields.items() if v is not None}
    if not fields:
        return jsonify(_serialize(existing))

    set_clause = ", ".join(f"{k} = :{k}" for k in fields.keys())
    fields["id"] = project_id
    db.execute(f"UPDATE projects SET {set_clause}, updated_at = datetime('now') WHERE id = :id", fields)
    db.commit()
    row = db.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    return jsonify(_serialize(row))


@bp.delete("/<int:project_id>")
@require_auth
def delete_project(project_id):
    db = get_db()
    existing = db.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not existing:
        raise NotFoundError("Project not found.")
    db.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    db.commit()
    return jsonify({"deleted": True, "id": project_id})
