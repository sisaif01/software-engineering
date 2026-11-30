"""Attendance sessions, QR / location check-in and reports (REQ-ATT)."""

from datetime import datetime, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models as m
from .. import repositories as repo
from ..config import settings
from ..errors import Conflict, Forbidden, NotFound, ServiceError
from ..schemas import CheckInRequest, ManualAttendance, SessionIn
from ..security import distance_meters, make_qr_token, new_qr_secret, qr_token_is_valid, qr_window
from .courses import ensure_teaches

EARLY_CHECK_IN = timedelta(minutes=10)  # students may check in from 10 minutes before the start


def open_session(db: Session, user: m.User, data: SessionIn) -> m.ClassSession:
    """REQ-ATT-01: faculty open an attendance session for one of their courses."""
    course = repo.get(db, m.Course, data.course_id)
    if course is None:
        raise NotFound("Course not found.")
    ensure_teaches(db, user, course)
    if data.room_id is not None and repo.get(db, m.Room, data.room_id) is None:
        raise NotFound("Room not found.")
    session = repo.add(
        db,
        m.ClassSession(
            course_id=course.course_id,
            room_id=data.room_id,
            start_time=data.start_time,
            end_time=data.end_time,
            is_open=True,
            qr_secret=new_qr_secret(),
            opened_by=user.user_id,
        ),
    )
    db.commit()
    return session


def close_session(db: Session, user: m.User, session_id: int) -> m.ClassSession:
    session = _own_session(db, user, session_id)
    session.is_open = False
    db.commit()
    return session


def current_qr_token(db: Session, user: m.User, session_id: int, now: float | None = None) -> tuple[str, int]:
    """The token shown on the classroom screen; it changes every QR interval."""
    session = _own_session(db, user, session_id)
    if not session.is_open:
        raise ServiceError("This attendance session is closed.")
    interval = settings.qr_interval_seconds
    window = qr_window(interval, now)
    elapsed = int((now if now is not None else datetime.now().timestamp()) % interval)
    return make_qr_token(session.session_id, session.qr_secret, window), interval - elapsed


def check_in(db: Session, user: m.User, data: CheckInRequest, now: datetime | None = None) -> m.Attendance:
    """REQ-ATT-03/04/05/06: a student checks in with the QR code (and location when required)."""
    now = now or datetime.now()
    student = repo.student_for_user(db, user.user_id)
    if student is None:
        raise Forbidden("Only students can check in.")

    session_id = _session_id_from_token(data.token)
    session = repo.get(db, m.ClassSession, session_id) if session_id else None
    if session is None or not qr_token_is_valid(
        data.token, session.session_id, session.qr_secret, settings.qr_interval_seconds, now.timestamp()
    ):
        raise ServiceError("This QR code is invalid or has expired. Please scan the code on the screen again.")
    if not session.is_open or not (session.start_time - EARLY_CHECK_IN <= now <= session.end_time):
        raise ServiceError("This attendance session is not open.")

    if not _is_enrolled(db, student.student_id, session):
        raise Forbidden(f"You are not enrolled in {session.course.code}.")
    if repo.attendance(db, session.session_id, student.student_id) is not None:
        raise Conflict("Your attendance for this session is already recorded.")

    method = "qr"
    if settings.attendance_require_location or (data.latitude is not None and data.longitude is not None):
        method = _check_location(session, data)

    record = m.Attendance(
        session_id=session.session_id,
        student_id=student.student_id,
        check_in=now,
        method=method,
        status="late" if now > session.start_time + timedelta(minutes=15) else "present",
        recorded_by=user.user_id,
    )
    db.add(record)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise Conflict("Your attendance for this session is already recorded.") from exc
    return record


def record_manually(db: Session, user: m.User, session_id: int, data: ManualAttendance) -> m.Attendance:
    """REQ-ATT-02/09: faculty mark or correct attendance; every change is logged with a reason."""
    session = _own_session(db, user, session_id)
    student = repo.get(db, m.Student, data.student_id)
    if student is None or not _is_enrolled(db, student.student_id, session):
        raise NotFound("This student is not enrolled in the course.")

    record = repo.attendance(db, session_id, student.student_id)
    if record is None:
        record = m.Attendance(
            session_id=session_id,
            student_id=student.student_id,
            check_in=datetime.now(),
            method="manual",
            status=data.status,
            recorded_by=user.user_id,
        )
        db.add(record)
    elif record.status != data.status:
        if not data.reason:
            raise ServiceError("A reason is required when changing an existing attendance record.")
        db.add(
            m.AttendanceCorrection(
                att_id=record.att_id,
                changed_by=user.user_id,
                old_status=record.status,
                new_status=data.status,
                reason=data.reason,
            )
        )
        record.status = data.status
    db.commit()
    return record


def session_report(db: Session, user: m.User, session_id: int) -> list[m.Attendance]:
    """REQ-ATT-08: faculty view attendance for their courses."""
    _own_session(db, user, session_id)
    return repo.attendance_for_session(db, session_id)


def my_attendance(db: Session, user: m.User) -> tuple[list[m.Attendance], list[dict]]:
    """REQ-ATT-07: students view their own records and a summary per course."""
    student = repo.student_for_user(db, user.user_id)
    if student is None:
        raise Forbidden("Only students have attendance records.")
    records = repo.attendance_for_student(db, student.student_id)
    attended_by_session = {r.session_id for r in records if r.status in ("present", "late")}
    summary = []
    for enrollment in repo.enrollments_for_student(db, student.student_id):
        sessions = [s for s in repo.sessions_for_course(db, enrollment.course_id) if s.start_time <= datetime.now()]
        attended = sum(1 for s in sessions if s.session_id in attended_by_session)
        summary.append(
            {
                "course_code": enrollment.course.code,
                "course_title": enrollment.course.title,
                "sessions": len(sessions),
                "attended": attended,
                "rate_percent": round(100 * attended / len(sessions), 1) if sessions else 0.0,
            }
        )
    return records, summary


def sessions_for_course(db: Session, user: m.User, course_id: int) -> list[m.ClassSession]:
    course = repo.get(db, m.Course, course_id)
    if course is None:
        raise NotFound("Course not found.")
    ensure_teaches(db, user, course)
    return repo.sessions_for_course(db, course_id)


# ---------- helpers ----------
def _is_enrolled(db: Session, student_id: int, session: m.ClassSession) -> bool:
    enrollment = repo.enrollment(db, student_id, session.course_id, session.course.semester)
    return enrollment is not None and enrollment.status == "active"


def _own_session(db: Session, user: m.User, session_id: int) -> m.ClassSession:
    session = repo.get(db, m.ClassSession, session_id)
    if session is None:
        raise NotFound("Attendance session not found.")
    ensure_teaches(db, user, session.course)
    return session


def _session_id_from_token(token: str) -> int | None:
    head = token.strip().split(".")[0]
    return int(head) if head.isdigit() else None


def _check_location(session: m.ClassSession, data: CheckInRequest) -> str:
    """REQ-ATT-04: the location is compared with the room and is not stored (NFR-PRIV-01)."""
    if data.latitude is None or data.longitude is None:
        raise ServiceError("Location is required for this session. Please allow location access and try again.")
    room = session.room
    if room is None or room.latitude is None or room.longitude is None:
        return "qr"  # no reference location for this room, so the QR check alone applies
    if distance_meters(data.latitude, data.longitude, room.latitude, room.longitude) > settings.attendance_radius_meters:
        raise ServiceError("You appear to be outside the classroom area. Attendance was not recorded.")
    return "qr_location"
