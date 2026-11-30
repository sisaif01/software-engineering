"""Shared request dependencies: database session, signed-in user and role checks (REQ-AUTH-05)."""

from collections.abc import Callable

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from .. import models as m
from ..database import get_db
from ..errors import Forbidden, Unauthorized


def current_user(request: Request, db: Session = Depends(get_db)) -> m.User:
    user_id = request.session.get("user_id")
    user = db.get(m.User, user_id) if user_id else None
    if user is None or not user.is_active:
        request.session.clear()
        raise Unauthorized("Please sign in.")
    return user


def require_role(*roles: str) -> Callable[..., m.User]:
    """Role checks run on the server for every protected request (NFR-SEC-02)."""

    def checker(user: m.User = Depends(current_user)) -> m.User:
        if user.role not in roles:
            raise Forbidden("You do not have permission to do this.")
        return user

    return checker


admin_only = require_role("admin")
faculty_or_admin = require_role("faculty", "admin")
student_only = require_role("student")
