"""Request and response formats (Layer 2 – User Communication).

Every request is validated here before it reaches the business logic (NFR-SEC-03).
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

Role = Literal["student", "faculty", "admin"]
RoomType = Literal["classroom", "laboratory", "hall", "office"]
Audience = Literal["all", "students", "faculty"]
AttendanceStatus = Literal["present", "late", "absent"]
ApplicationStatus = Literal["submitted", "under_review", "accepted", "rejected"]


class Model(BaseModel):
    model_config = ConfigDict(from_attributes=True, str_strip_whitespace=True)


class Message(Model):
    message: str


# ---------- auth and users ----------
class LoginRequest(Model):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(Model):
    user_id: int
    email: str
    full_name: str
    role: Role
    is_active: bool
    student_number: str | None = None
    employee_id: str | None = None
    dept_id: int | None = None


class UserCreate(Model):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)
    role: Role
    dept_id: int | None = None
    student_number: str | None = Field(default=None, max_length=20)
    employee_id: str | None = Field(default=None, max_length=20)

    @model_validator(mode="after")
    def _identifier_for_role(self):
        if self.role == "student" and not self.student_number:
            raise ValueError("student_number is required for a student account")
        if self.role == "faculty" and not self.employee_id:
            raise ValueError("employee_id is required for a faculty account")
        return self


class UserUpdate(Model):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    dept_id: int | None = None
    is_active: bool | None = None


class DepartmentIn(Model):
    name: str = Field(min_length=2, max_length=120)
    head: str | None = Field(default=None, max_length=120)


class DepartmentOut(DepartmentIn):
    dept_id: int


# ---------- courses ----------
class CourseIn(Model):
    code: str = Field(min_length=2, max_length=20)
    title: str = Field(min_length=2, max_length=200)
    credits: int = Field(gt=0, le=10)
    semester: str = Field(min_length=4, max_length=20)
    dept_id: int | None = None
    faculty_id: int | None = None
    capacity: int | None = Field(default=None, gt=0)


class CourseUpdate(Model):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    faculty_id: int | None = None
    capacity: int | None = Field(default=None, gt=0)
    is_active: bool | None = None


class CourseOut(Model):
    course_id: int
    code: str
    title: str
    credits: int
    semester: str
    dept_id: int | None
    faculty_id: int | None
    faculty_name: str | None = None
    capacity: int | None
    enrolled: int = 0
    is_active: bool


class EnrollmentOut(Model):
    enroll_id: int
    course_id: int
    course_code: str
    course_title: str
    semester: str
    status: str
    enrolled_at: datetime | None


class StudentListItem(Model):
    student_id: int
    student_number: str
    full_name: str
    email: str


# ---------- attendance ----------
class SessionIn(Model):
    course_id: int
    room_id: int | None = None
    start_time: datetime
    end_time: datetime

    @model_validator(mode="after")
    def _times(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class SessionOut(Model):
    session_id: int
    course_id: int
    course_code: str
    room_id: int | None
    start_time: datetime
    end_time: datetime
    is_open: bool


class QrTokenOut(Model):
    session_id: int
    token: str
    expires_in_seconds: int


class CheckInRequest(Model):
    token: str = Field(min_length=5, max_length=80)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class ManualAttendance(Model):
    student_id: int
    status: AttendanceStatus
    reason: str | None = Field(default=None, max_length=255)


class AttendanceOut(Model):
    att_id: int
    session_id: int
    student_id: int
    student_name: str | None = None
    course_code: str | None = None
    check_in: datetime
    method: str
    status: str


class AttendanceSummary(Model):
    course_code: str
    course_title: str
    sessions: int
    attended: int
    rate_percent: float


# ---------- rooms and bookings ----------
class RoomOut(Model):
    room_id: int
    building_id: int
    building_name: str
    room_no: str
    type: RoomType
    capacity: int


class RoomIn(Model):
    building_id: int
    room_no: str = Field(min_length=1, max_length=20)
    type: RoomType
    capacity: int = Field(gt=0)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class BookingIn(Model):
    room_id: int
    start_time: datetime
    end_time: datetime
    purpose: str = Field(min_length=3, max_length=255)

    @model_validator(mode="after")
    def _times(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class BookingOut(Model):
    booking_id: int
    room_id: int
    room_label: str
    user_id: int
    user_name: str
    start_time: datetime
    end_time: datetime
    purpose: str
    status: str


class BookingDecision(Model):
    approve: bool


# ---------- announcements ----------
class AnnouncementIn(Model):
    title: str = Field(min_length=3, max_length=200)
    body: str = Field(min_length=1, max_length=5000)
    audience: Audience = "all"


class AnnouncementUpdate(Model):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    body: str | None = Field(default=None, min_length=1, max_length=5000)
    audience: Audience | None = None
    withdraw: bool = False


class AnnouncementOut(Model):
    announcement_id: int
    title: str
    body: str
    audience: Audience
    status: str
    author_name: str
    published_at: datetime | None
    updated_at: datetime | None


# ---------- campus map ----------
class BuildingIn(Model):
    name: str = Field(min_length=2, max_length=120)
    floors: int = Field(default=1, gt=0, le=100)
    description: str | None = Field(default=None, max_length=1000)
    map_x: float | None = Field(default=None, ge=0, le=100)
    map_y: float | None = Field(default=None, ge=0, le=100)


class BuildingOut(BuildingIn):
    building_id: int
    rooms: list[RoomOut] = []


# ---------- admissions ----------
class ApplicantIn(Model):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    dept_id: int | None = None


class ApplicantStatusUpdate(Model):
    status: ApplicationStatus


class StatusHistoryOut(Model):
    status: str
    changed_by: int
    changed_at: datetime | None


class ApplicantOut(Model):
    applicant_id: int
    application_ref: str
    full_name: str
    email: str
    dept_id: int | None
    status: ApplicationStatus
    student_id: int | None
    created_at: datetime | None
    history: list[StatusHistoryOut] = []


class ConvertRequest(Model):
    initial_password: str = Field(min_length=8, max_length=128)

    @field_validator("initial_password")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("initial_password must not be blank")
        return value
