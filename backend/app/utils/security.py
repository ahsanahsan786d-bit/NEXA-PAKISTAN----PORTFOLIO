"""
Auth & security utilities.

- Passwords: hashed with Werkzeug's PBKDF2-SHA256 (salted, industry-standard
  for a dependency-light stack; swap for argon2/bcrypt if you add the package).
- Sessions: stateless JWTs (PyJWT), short-lived, verified on every protected route.
- Rate limiting: simple in-memory fixed-window limiter on the login endpoint
  to blunt brute-force attempts. For multi-process production deployments,
  replace the in-memory store with Redis.
"""
import time
import jwt
from functools import wraps
from collections import defaultdict, deque
from flask import request, g, current_app
from werkzeug.security import generate_password_hash, check_password_hash

from .errors import AuthError, RateLimitError


def hash_password(plain_password: str) -> str:
    return generate_password_hash(plain_password, method="pbkdf2:sha256", salt_length=16)


def verify_password(plain_password: str, password_hash: str) -> bool:
    return check_password_hash(password_hash, plain_password)


def issue_token(user_id: int, email: str) -> str:
    now = time.time()
    payload = {
        "sub": user_id,
        "email": email,
        "iat": now,
        "exp": now + current_app.config["JWT_EXPIRES"].total_seconds(),
    }
    return jwt.encode(payload, current_app.config["JWT_SECRET"], algorithm=current_app.config["JWT_ALGORITHM"])


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(
            token,
            current_app.config["JWT_SECRET"],
            algorithms=[current_app.config["JWT_ALGORITHM"]],
        )
    except jwt.ExpiredSignatureError:
        raise AuthError("Session expired. Please log in again.", error_code="token_expired")
    except jwt.InvalidTokenError:
        raise AuthError("Invalid authentication token.", error_code="token_invalid")


def get_bearer_token():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    return header.split(" ", 1)[1].strip()


def require_auth(fn):
    """Decorator: protects a route, requires a valid JWT, attaches g.current_user."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = get_bearer_token()
        if not token:
            raise AuthError("Authentication required.")
        payload = decode_token(token)
        g.current_user = {"id": payload["sub"], "email": payload["email"]}
        return fn(*args, **kwargs)
    return wrapper


def is_authenticated_admin() -> bool:
    """
    Non-raising auth check for routes that behave differently for logged-in
    admins vs the public (e.g. showing draft content). Returns False on any
    missing/invalid/expired token instead of raising.
    """
    token = get_bearer_token()
    if not token:
        return False
    try:
        decode_token(token)
        return True
    except AuthError:
        return False


# ---- simple in-memory rate limiter (per-process; fine for single-instance deploys) ----
_attempts = defaultdict(deque)


def reset_rate_limits():
    """Clear all rate-limit buckets. Intended for test isolation only."""
    _attempts.clear()


def rate_limit(key: str, limit: int, window_seconds: int):
    now = time.time()
    bucket = _attempts[key]
    while bucket and now - bucket[0] > window_seconds:
        bucket.popleft()
    if len(bucket) >= limit:
        retry_after = int(window_seconds - (now - bucket[0]))
        raise RateLimitError(
            f"Too many attempts. Try again in {max(retry_after, 1)}s.",
            details={"retry_after_seconds": max(retry_after, 1)},
        )
    bucket.append(now)
