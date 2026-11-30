import secrets

from fastapi import Header

from app.config import get_admin_token
from app.errors import AppError


def require_admin(x_admin_token: str | None = Header(default=None)) -> None:
    """X-Admin-Token 헤더 검사: 없으면 401, 틀리면 403."""
    if not x_admin_token:
        raise AppError(401, "UNAUTHORIZED", "admin token is required")

    expected = get_admin_token()
    if expected is None or not secrets.compare_digest(x_admin_token.encode(), expected.encode()):
        raise AppError(403, "FORBIDDEN", "invalid admin token")
