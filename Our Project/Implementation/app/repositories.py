"""Data access (Layer 4 – Information Retrieval / Data Access).

All database queries live here so the business logic layer never builds SQL itself.
SQLAlchemy always sends parameterised queries.
"""
from datetime import datetime

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from . import models as m


# ---------- generic ----------
def get(db: Session, model, key):
    return db.get(model, key)


def add(db: Session, obj):
    db.add(obj)
    db.flush()
    return obj


def log_action(db: Session, user_id: int | None, action: str, detail: str) -> None:
    db.add(m.AuditLog(user_id=user_id, action=action, detail=detail[:255]))


# ---------- users ----------
def user_by_email(db: Session, email: str) -> m.User | None:
    return db.scalar(select(m.User).where(func.lower(m.User.email) == email.lower()))


def student_by_number(db: Session, number: str) -> m.Student | None:
    return db.scalar(select(m.Student).where(m.Student.student_number == number))


def faculty_by_employee_id(db: Session, employee_id: str) -> m.Faculty | None:
    return db.scalar(select(m.Faculty).where(m.Faculty.employee_id == employee_id))


def student_for_user(db: Session, user_id: int) -> m.Student | None:
    return db.scalar(select(m.Student).where(m.Student.user_id == user_id))


def faculty_for_user(db: Session, user_id: int) -> m.Faculty | None:
    return db.scalar(select(m.Faculty).where(m.Faculty.user_id == user_id))


def search_users(db: Session, query: str | None, role: str | None) -> list[m.User]:
    stmt = select(m.User).order_by(m.User.full_name)
    if role:
        stmt = stmt.where(m.User.role == role)
    if query:
        like = f"%{query.lower()}%"
        stmt = stmt.where(or_(func.lower(m.User.full_name).like(like), func.lower(m.User.email).like(like)))
    return list(db.scalars(stmt))


def departments(db: Session) -> list[m.Department]:
    return list(db.scalars(select(m.Department).order_by(m.Department.name)))


# ---------- courses and enrollment ----------
def courses(db: Session, semester: str | None, active_only: bool) -> list[m.Course]:
    stmt = select(m.Course).order_by(m.Course.code)
    if semester:
        stmt = stmt.where(m.Course.semester == semester)
    if active_only:
        stmt = stmt.where(m.Course.is_active.is_(True))
    return list(db.scalars(stmt))


def course_by_code(db: Session, code: str) -> m.Course | None:
    return db.scalar(select(m.Course).where(func.lower(m.Course.code) == code.lower()))


def courses_taught_by(db: Session, faculty_id: int) -> list[m.Course]:
    return list(db.scalars(select(m.Course).where(m.Course.faculty_id == faculty_id).order_by(m.Course.code)))


def enrollment(db: Session, student_id: int, course_id: int, semester: str) -> m.Enrollment | None:
    return db.scalar(select(m.Enrollment).where(
        m.Enrollment.student_id == student_id, m.Enrollment.course_id == course_id,
        m.Enrollment.semester == semester))


def active_enrollment_count(db: Session, course_id: int, semester: str) -> int:
    return db.scalar(select(func.count()).select_from(m.Enrollment).where(
        m.Enrollment.course_id == course_id, m.Enrollment.semester == semester,
        m.Enrollment.status == "active")) or 0


def enrollments_for_student(db: Session, student_id: int) -> list[m.Enrollment]:
    return list(db.scalars(select(m.Enrollment).where(m.Enrollment.student_id == student_id,
                                                      m.Enrollment.status == "active")))


def enrolled_students(db: Session, course_id: int) -> list[m.Student]:
    return list(db.scalars(select(m.Student).join(m.Enrollment).where(
        m.Enrollment.course_id == course_id, m.Enrollment.status == "active")))


# ---------- attendance ----------
def attendance(db: Session, session_id: int, student_id: int) -> m.Attendance | None:
    return db.scalar(select(m.Attendance).where(m.Attendance.session_id == session_id,
                                                m.Attendance.student_id == student_id))


def attendance_for_session(db: Session, session_id: int) -> list[m.Attendance]:
    return list(db.scalars(select(m.Attendance).where(m.Attendance.session_id == session_id)))


def attendance_for_student(db: Session, student_id: int) -> list[m.Attendance]:
    return list(db.scalars(select(m.Attendance).where(m.Attendance.student_id == student_id)
                           .order_by(m.Attendance.check_in.desc())))


def sessions_for_course(db: Session, course_id: int) -> list[m.ClassSession]:
    return list(db.scalars(select(m.ClassSession).where(m.ClassSession.course_id == course_id)
                           .order_by(m.ClassSession.start_time)))


# ---------- rooms and bookings ----------
def rooms(db: Session, room_type: str | None, min_capacity: int | None) -> list[m.Room]:
    stmt = select(m.Room).order_by(m.Room.building_id, m.Room.room_no)
    if room_type:
        stmt = stmt.where(m.Room.type == room_type)
    if min_capacity:
        stmt = stmt.where(m.Room.capacity >= min_capacity)
    return list(db.scalars(stmt))


def overlapping_bookings(db: Session, room_id: int, start: datetime, end: datetime,
                         statuses: tuple[str, ...], exclude_id: int | None = None) -> list[m.Booking]:
    """Bookings for the room whose time range overlaps [start, end)."""
    stmt = select(m.Booking).where(m.Booking.room_id == room_id, m.Booking.status.in_(statuses),
                                   and_(m.Booking.start_time < end, m.Booking.end_time > start))
    if exclude_id is not None:
        stmt = stmt.where(m.Booking.booking_id != exclude_id)
    return list(db.scalars(stmt))


def bookings(db: Session, user_id: int | None = None, status: str | None = None) -> list[m.Booking]:
    stmt = select(m.Booking).order_by(m.Booking.start_time)
    if user_id is not None:
        stmt = stmt.where(m.Booking.user_id == user_id)
    if status:
        stmt = stmt.where(m.Booking.status == status)
    return list(db.scalars(stmt))


# ---------- announcements ----------
def announcements(db: Session, audiences: tuple[str, ...] | None, include_withdrawn: bool) -> list[m.Announcement]:
    stmt = select(m.Announcement).order_by(m.Announcement.published_at.desc(), m.Announcement.announcement_id.desc())
    if audiences is not None:
        stmt = stmt.where(m.Announcement.audience.in_(audiences))
    if not include_withdrawn:
        stmt = stmt.where(m.Announcement.status == "published")
    return list(db.scalars(stmt))


# ---------- campus map ----------
def buildings(db: Session, query: str | None) -> list[m.Building]:
    stmt = select(m.Building).order_by(m.Building.name)
    if query:
        like = f"%{query.lower()}%"
        stmt = stmt.where(or_(func.lower(m.Building.name).like(like), func.lower(m.Building.description).like(like)))
    return list(db.scalars(stmt))


# ---------- admissions ----------
def applicants(db: Session, status: str | None) -> list[m.Applicant]:
    stmt = select(m.Applicant).order_by(m.Applicant.created_at.desc(), m.Applicant.applicant_id.desc())
    if status:
        stmt = stmt.where(m.Applicant.status == status)
    return list(db.scalars(stmt))


def applicant_count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(m.Applicant)) or 0


def status_history(db: Session, applicant_id: int) -> list[m.ApplicationStatusHistory]:
    return list(db.scalars(select(m.ApplicationStatusHistory)
                           .where(m.ApplicationStatusHistory.applicant_id == applicant_id)
                           .order_by(m.ApplicationStatusHistory.history_id)))


def next_student_number(db: Session, year: int) -> str:
    prefix = str(year)
    numbers = db.scalars(select(m.Student.student_number).where(m.Student.student_number.like(f"{prefix}%")))
    highest = max((int(n[len(prefix):]) for n in numbers if n[len(prefix):].isdigit()), default=0)
    return f"{prefix}{highest + 1:04d}"
