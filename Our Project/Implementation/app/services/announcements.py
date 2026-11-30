"""Announcements (REQ-NOTICE)."""

from datetime import datetime

from sqlalchemy.orm import Session

from .. import models as m
from .. import repositories as repo
from ..errors import Forbidden, NotFound, ServiceError
from ..schemas import AnnouncementIn, AnnouncementUpdate

AUDIENCES_FOR_ROLE = {"student": ("all", "students"), "faculty": ("all", "faculty"), "admin": None}


def list_for(db: Session, user: m.User) -> list[m.Announcement]:
    """REQ-NOTICE-03: each user sees announcements meant for them; admins see everything."""
    return repo.announcements(db, AUDIENCES_FOR_ROLE[user.role], include_withdrawn=user.role == "admin")


def publish(db: Session, user: m.User, data: AnnouncementIn) -> m.Announcement:
    """REQ-NOTICE-01/02/05: faculty and administrators publish to a chosen audience."""
    if user.role not in ("faculty", "admin"):
        raise Forbidden("Only faculty and administrators can publish announcements.")
    item = repo.add(
        db,
        m.Announcement(
            author_id=user.user_id,
            title=data.title,
            body=data.body,
            audience=data.audience,
            status="published",
            published_at=datetime.now(),
        ),
    )
    db.commit()
    return item


def update(db: Session, user: m.User, announcement_id: int, data: AnnouncementUpdate) -> m.Announcement:
    """REQ-NOTICE-04: the author or an administrator may edit or withdraw."""
    item = repo.get(db, m.Announcement, announcement_id)
    if item is None:
        raise NotFound("Announcement not found.")
    if item.author_id != user.user_id and user.role != "admin":
        raise Forbidden("Only the author or an administrator can change this announcement.")
    if item.status == "withdrawn":
        raise ServiceError("This announcement has been withdrawn.")
    for field in ("title", "body", "audience"):
        value = getattr(data, field)
        if value is not None:
            setattr(item, field, value)
    if data.withdraw:
        item.status = "withdrawn"
    item.updated_at = datetime.now()
    db.commit()
    return item
