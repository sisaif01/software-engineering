"""Database tables (Layer 5 – System Database).

Extends the team ER diagram with the USER, BOOKING, ANNOUNCEMENT, APPLICANT and AUDIT_LOG
tables required by the SRS core and extended features.
"""
from datetime import datetime

from sqlalchemy import (Boolean, CheckConstraint, DateTime, Float, ForeignKey, Integer, String, Text,
                        UniqueConstraint, func)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base

ROLES = ("student", "faculty", "admin")
ENROLLMENT_STATUSES = ("active", "dropped")
ATTENDANCE_STATUSES = ("present", "late", "absent")
ATTENDANCE_METHODS = ("qr", "qr_location", "manual")
ROOM_TYPES = ("classroom", "laboratory", "hall", "office")
BOOKING_STATUSES = ("pending", "approved", "rejected", "cancelled")
AUDIENCES = ("all", "students", "faculty")
ANNOUNCEMENT_STATUSES = ("published", "withdrawn")
APPLICATION_STATUSES = ("submitted", "under_review", "accepted", "rejected")


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class Department(Base):
    """Academic department that employs faculty, offers courses and enrolls students."""
    __tablename__ = "department"
    dept_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    head: Mapped[str | None] = mapped_column(String(120))


class User(Base):
    """Login identity and role (REQ-AUTH)."""
    __tablename__ = "app_user"
    __table_args__ = (CheckConstraint(_in("role", ROLES), name="ck_user_role"),)
    user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(20))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    student: Mapped["Student | None"] = relationship(back_populates="user", uselist=False)
    faculty: Mapped["Faculty | None"] = relationship(back_populates="user", uselist=False)


class Student(Base):
    """Student profile linked to a user account (REQ-USER-01)."""
    __tablename__ = "student"
    student_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("app_user.user_id"), unique=True)
    student_number: Mapped[str] = mapped_column(String(20), unique=True)
    dept_id: Mapped[int | None] = mapped_column(ForeignKey("department.dept_id"))
    rfid_tag: Mapped[str | None] = mapped_column(String(40), unique=True)

    user: Mapped[User] = relationship(back_populates="student")


class Faculty(Base):
    """Faculty profile linked to a user account (REQ-USER-02)."""
    __tablename__ = "faculty"
    faculty_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("app_user.user_id"), unique=True)
    employee_id: Mapped[str] = mapped_column(String(20), unique=True)
    dept_id: Mapped[int | None] = mapped_column(ForeignKey("department.dept_id"))

    user: Mapped[User] = relationship(back_populates="faculty")


class Course(Base):
    """Course offered in a semester, with an optional capacity (REQ-COURSE)."""
    __tablename__ = "course"
    __table_args__ = (CheckConstraint("credits > 0", name="ck_course_credits"),
                      CheckConstraint("capacity IS NULL OR capacity > 0", name="ck_course_capacity"))
    course_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    title: Mapped[str] = mapped_column(String(200))
    credits: Mapped[int] = mapped_column(Integer)
    dept_id: Mapped[int | None] = mapped_column(ForeignKey("department.dept_id"))
    faculty_id: Mapped[int | None] = mapped_column(ForeignKey("faculty.faculty_id"))
    semester: Mapped[str] = mapped_column(String(20), index=True)
    capacity: Mapped[int | None] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    faculty: Mapped[Faculty | None] = relationship()


class Enrollment(Base):
    """REQ-COURSE-04: one active enrollment per student, course and semester."""
    __tablename__ = "enrollment"
    __table_args__ = (UniqueConstraint("student_id", "course_id", "semester", name="uq_enrollment"),
                      CheckConstraint(_in("status", ENROLLMENT_STATUSES), name="ck_enrollment_status"))
    enroll_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("student.student_id"))
    course_id: Mapped[int] = mapped_column(ForeignKey("course.course_id"))
    semester: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), default="active")
    grade: Mapped[str | None] = mapped_column(String(5))
    enrolled_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    course: Mapped[Course] = relationship()
    student: Mapped[Student] = relationship()


class Building(Base):
    """Campus building shown on the campus map (REQ-MAP)."""
    __tablename__ = "building"
    building_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    floors: Mapped[int] = mapped_column(Integer, default=1)
    description: Mapped[str | None] = mapped_column(Text)
    map_x: Mapped[float | None] = mapped_column(Float)  # position on the campus map, 0–100 %
    map_y: Mapped[float | None] = mapped_column(Float)

    rooms: Mapped[list["Room"]] = relationship(back_populates="building", order_by="Room.room_no")


class Room(Base):
    """Room or laboratory that can host classes and be booked (REQ-BOOK)."""
    __tablename__ = "room"
    __table_args__ = (UniqueConstraint("building_id", "room_no", name="uq_room"),
                      CheckConstraint(_in("type", ROOM_TYPES), name="ck_room_type"),
                      CheckConstraint("capacity > 0", name="ck_room_capacity"))
    room_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("building.building_id"))
    room_no: Mapped[str] = mapped_column(String(20))
    type: Mapped[str] = mapped_column(String(20))
    capacity: Mapped[int] = mapped_column(Integer)
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)

    building: Mapped[Building] = relationship(back_populates="rooms")


class ClassSession(Base):
    """An attendance session opened by faculty (REQ-ATT-01)."""
    __tablename__ = "class_session"
    __table_args__ = (CheckConstraint("end_time > start_time", name="ck_session_times"),)
    session_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("course.course_id"))
    room_id: Mapped[int | None] = mapped_column(ForeignKey("room.room_id"))
    start_time: Mapped[datetime] = mapped_column(DateTime)
    end_time: Mapped[datetime] = mapped_column(DateTime)
    is_open: Mapped[bool] = mapped_column(Boolean, default=True)
    qr_secret: Mapped[str] = mapped_column(String(64))
    opened_by: Mapped[int] = mapped_column(ForeignKey("app_user.user_id"))

    course: Mapped[Course] = relationship()
    room: Mapped[Room | None] = relationship()


class Attendance(Base):
    """REQ-ATT-05/06: one record per student and session."""
    __tablename__ = "attendance"
    __table_args__ = (UniqueConstraint("session_id", "student_id", name="uq_attendance"),
                      CheckConstraint(_in("status", ATTENDANCE_STATUSES), name="ck_attendance_status"),
                      CheckConstraint(_in("method", ATTENDANCE_METHODS), name="ck_attendance_method"))
    att_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("class_session.session_id"))
    student_id: Mapped[int] = mapped_column(ForeignKey("student.student_id"))
    check_in: Mapped[datetime] = mapped_column(DateTime)
    method: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), default="present")
    recorded_by: Mapped[int] = mapped_column(ForeignKey("app_user.user_id"))

    session: Mapped[ClassSession] = relationship()
    student: Mapped[Student] = relationship()


class AttendanceCorrection(Base):
    """REQ-ATT-09: who changed an attendance record, when and why."""
    __tablename__ = "attendance_correction"
    correction_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    att_id: Mapped[int] = mapped_column(ForeignKey("attendance.att_id"))
    changed_by: Mapped[int] = mapped_column(ForeignKey("app_user.user_id"))
    old_status: Mapped[str] = mapped_column(String(20))
    new_status: Mapped[str] = mapped_column(String(20))
    reason: Mapped[str] = mapped_column(String(255))
    changed_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Booking(Base):
    """REQ-BOOK: room and laboratory reservations."""
    __tablename__ = "booking"
    __table_args__ = (CheckConstraint("end_time > start_time", name="ck_booking_times"),
                      CheckConstraint(_in("status", BOOKING_STATUSES), name="ck_booking_status"))
    booking_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("room.room_id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("app_user.user_id"))
    start_time: Mapped[datetime] = mapped_column(DateTime)
    end_time: Mapped[datetime] = mapped_column(DateTime)
    purpose: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    room: Mapped[Room] = relationship()
    user: Mapped[User] = relationship()


class Announcement(Base):
    """REQ-NOTICE: campus notices for a selected audience."""
    __tablename__ = "announcement"
    __table_args__ = (CheckConstraint(_in("audience", AUDIENCES), name="ck_announcement_audience"),
                      CheckConstraint(_in("status", ANNOUNCEMENT_STATUSES), name="ck_announcement_status"))
    announcement_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("app_user.user_id"))
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    audience: Mapped[str] = mapped_column(String(20), default="all")
    status: Mapped[str] = mapped_column(String(20), default="published")
    published_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime)

    author: Mapped[User] = relationship()


class Applicant(Base):
    """REQ-ADM: admission applications."""
    __tablename__ = "applicant"
    __table_args__ = (CheckConstraint(_in("status", APPLICATION_STATUSES), name="ck_applicant_status"),)
    applicant_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_ref: Mapped[str] = mapped_column(String(20), unique=True)
    full_name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255))
    dept_id: Mapped[int | None] = mapped_column(ForeignKey("department.dept_id"))
    status: Mapped[str] = mapped_column(String(20), default="submitted")
    student_id: Mapped[int | None] = mapped_column(ForeignKey("student.student_id"), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class ApplicationStatusHistory(Base):
    """REQ-ADM-03: date and user responsible for each status change."""
    __tablename__ = "application_status_history"
    history_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    applicant_id: Mapped[int] = mapped_column(ForeignKey("applicant.applicant_id"))
    status: Mapped[str] = mapped_column(String(20))
    changed_by: Mapped[int] = mapped_column(ForeignKey("app_user.user_id"))
    changed_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class AuditLog(Base):
    """NFR-SEC-05: sensitive administrative actions."""
    __tablename__ = "audit_log"
    log_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("app_user.user_id"))
    action: Mapped[str] = mapped_column(String(60))
    detail: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
