"""Authentication, password hashing, JWT tokens, and RBAC decorators."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from functools import wraps
from typing import Any, Callable, Optional

import bcrypt
import jwt
from flask import g, jsonify, request

from backend.config import Config


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    if not password or not password_hash:
        return False
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def create_access_token(user_id: str, email: str, role: str, name: str) -> str:
    """Generate a signed JWT access token."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "name": name,
        "iat": now,
        "exp": now + timedelta(hours=Config.JWT_EXPIRY_HOURS),
    }
    return jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm="HS256")


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT access token."""
    return jwt.decode(token, Config.JWT_SECRET_KEY, algorithms=["HS256"])


def _extract_bearer_token() -> Optional[str]:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1].strip()
        return token or None
    return None


def token_required(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Require a valid JWT bearer token."""

    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        token = _extract_bearer_token()
        if not token:
            return jsonify({"error": "Authentication required. Missing Bearer token."}), 401
        try:
            payload = decode_access_token(token)
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Session expired. Please log in again."}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid authentication token."}), 401

        g.current_user = {
            "user_id": payload["sub"],
            "email": payload["email"],
            "role": payload["role"],
            "name": payload.get("name", ""),
        }
        return fn(*args, **kwargs)

    return wrapper


def optional_token(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Populate g.current_user if a valid token is present, otherwise None."""

    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        token = _extract_bearer_token()
        g.current_user = None
        if token:
            try:
                payload = decode_access_token(token)
                g.current_user = {
                    "user_id": payload["sub"],
                    "email": payload["email"],
                    "role": payload["role"],
                    "name": payload.get("name", ""),
                }
            except jwt.InvalidTokenError:
                return jsonify({"error": "Invalid or expired authentication token."}), 401
        return fn(*args, **kwargs)

    return wrapper


def admin_required(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Require an authenticated user with the 'admin' role."""

    @wraps(fn)
    @token_required
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if g.current_user.get("role") != "admin":
            return jsonify({"error": "Administrator access required."}), 403
        return fn(*args, **kwargs)

    return wrapper
