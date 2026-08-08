"""
Small, dependency-free input validation helpers.

Each function raises app.utils.errors.ValidationError on failure so routes
can validate a whole payload and get one consistent error shape back.
"""
import re
from .errors import ValidationError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
URL_RE = re.compile(r"^https?://[^\s]+$")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def require_fields(data, fields):
    if not isinstance(data, dict):
        raise ValidationError("Request body must be a JSON object.")
    missing = [f for f in fields if data.get(f) in (None, "")]
    if missing:
        raise ValidationError(
            "Missing required field(s).",
            details={"missing_fields": missing},
        )


def validate_string(value, field, min_len=1, max_len=5000, required=True):
    if value in (None, ""):
        if required:
            raise ValidationError(f"'{field}' is required.")
        return None
    if not isinstance(value, str):
        raise ValidationError(f"'{field}' must be a string.")
    value = value.strip()
    if len(value) < min_len:
        raise ValidationError(f"'{field}' must be at least {min_len} character(s).")
    if len(value) > max_len:
        raise ValidationError(f"'{field}' must be at most {max_len} characters.")
    return value


def validate_email(value, field="email"):
    value = validate_string(value, field, min_len=5, max_len=254)
    if not EMAIL_RE.match(value):
        raise ValidationError(f"'{field}' must be a valid email address.")
    return value.lower()


def validate_url(value, field, required=False):
    if value in (None, ""):
        if required:
            raise ValidationError(f"'{field}' is required.")
        return None
    value = value.strip()
    if not URL_RE.match(value):
        raise ValidationError(f"'{field}' must be a valid http(s) URL.")
    if len(value) > 2048:
        raise ValidationError(f"'{field}' is too long.")
    return value


def validate_int(value, field, min_val=None, max_val=None, required=True, default=None):
    if value in (None, ""):
        if required:
            raise ValidationError(f"'{field}' is required.")
        return default
    try:
        value = int(value)
    except (TypeError, ValueError):
        raise ValidationError(f"'{field}' must be an integer.")
    if min_val is not None and value < min_val:
        raise ValidationError(f"'{field}' must be >= {min_val}.")
    if max_val is not None and value > max_val:
        raise ValidationError(f"'{field}' must be <= {max_val}.")
    return value


def validate_bool(value, default=False):
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ("1", "true", "yes", "on")


def slugify(text):
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")
