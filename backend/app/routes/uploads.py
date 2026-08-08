"""
Admin-only file upload endpoint.

Files are stored on local disk under UPLOAD_DIR (served as static files by
the frontend/Nginx) and named with a random token to avoid collisions and to
avoid leaking the original filename. Validates extension, and Flask's
MAX_CONTENT_LENGTH config caps the request body size at the WSGI level.
"""
import os
import secrets
from flask import Blueprint, request, jsonify, current_app

from ..utils.security import require_auth
from ..utils.errors import ValidationError

bp = Blueprint("uploads", __name__, url_prefix="/api/uploads")


def _extension(filename: str) -> str:
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


@bp.post("")
@require_auth
def upload_file():
    if "file" not in request.files:
        raise ValidationError("No file provided under the 'file' field.")

    file = request.files["file"]
    if not file or file.filename == "":
        raise ValidationError("No file selected.")

    kind = request.form.get("kind", "image")  # "image" | "document"
    cfg = current_app.config
    allowed = cfg["ALLOWED_IMAGE_EXTENSIONS"] if kind == "image" else cfg["ALLOWED_DOCUMENT_EXTENSIONS"]

    ext = _extension(file.filename)
    if ext not in allowed:
        raise ValidationError(
            f"Unsupported file type '.{ext}'.",
            details={"allowed": sorted(allowed)},
        )

    os.makedirs(cfg["UPLOAD_DIR"], exist_ok=True)
    safe_name = f"{secrets.token_hex(12)}.{ext}"
    dest_path = os.path.join(cfg["UPLOAD_DIR"], safe_name)
    file.save(dest_path)

    url = f"{cfg['UPLOAD_URL_PREFIX']}/{safe_name}"
    return jsonify({"url": url, "filename": safe_name, "kind": kind}), 201
