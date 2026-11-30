"""Turn database objects into API response models."""

from sqlalchemy.orm import Session

from .. import models as m
from .. import repositories as repo
from .. import schemas as s


def user_out(user: m.User) -> s.UserOut:
    profile = user.student or user.faculty
    return s.UserOut(
        user_id=user.user_id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
        student_number=user.student.student_number if user.student else None,
        employee_id=user.faculty.employee_id if user.faculty else None,
        dept_id=profile.dept_id if profile else None,
    )


def course_out(db: Session, course: m.Course) -> s.CourseOut:
    return s.CourseOut(
        course_id=course.course_id,
        code=course.code,
        title=course.title,
        credits=course.credits,
        semester=course.semester,
        dept_id=course.dept_id,
        faculty_id=course.faculty_id,
        faculty_name=course.faculty.user.full_name if course.faculty else None,
        capacity=course.capacity,
        is_active=course.is_active,
        enrolled=repo.active_enrollment_count(db, course.course_id, course.semester),
    )


def enrollment_out(e: m.Enrollment) -> s.EnrollmentOut:
    return s.EnrollmentOut(
        enroll_id=e.enroll_id,
        course_id=e.course_id,
        course_code=e.course.code,
        course_title=e.course.title,
        semester=e.semester,
        status=e.status,
        enrolled_at=e.enrolled_at,
    )


def student_item(st: m.Student) -> s.StudentListItem:
    return s.StudentListItem(
        student_id=st.student_id, student_number=st.student_number, full_name=st.user.full_name, email=st.user.email
    )


def session_out(cs: m.ClassSession) -> s.SessionOut:
    return s.SessionOut(
        session_id=cs.session_id,
        course_id=cs.course_id,
        course_code=cs.course.code,
        room_id=cs.room_id,
        start_time=cs.start_time,
        end_time=cs.end_time,
        is_open=cs.is_open,
    )


def attendance_out(a: m.Attendance) -> s.AttendanceOut:
    return s.AttendanceOut(
        att_id=a.att_id,
        session_id=a.session_id,
        student_id=a.student_id,
        student_name=a.student.user.full_name,
        course_code=a.session.course.code,
        check_in=a.check_in,
        method=a.method,
        status=a.status,
    )


def room_out(r: m.Room) -> s.RoomOut:
    return s.RoomOut(
        room_id=r.room_id,
        building_id=r.building_id,
        building_name=r.building.name,
        room_no=r.room_no,
        type=r.type,
        capacity=r.capacity,
    )


def booking_out(b: m.Booking) -> s.BookingOut:
    return s.BookingOut(
        booking_id=b.booking_id,
        room_id=b.room_id,
        room_label=f"{b.room.building.name} {b.room.room_no}",
        user_id=b.user_id,
        user_name=b.user.full_name,
        start_time=b.start_time,
        end_time=b.end_time,
        purpose=b.purpose,
        status=b.status,
    )


def announcement_out(a: m.Announcement) -> s.AnnouncementOut:
    return s.AnnouncementOut(
        announcement_id=a.announcement_id,
        title=a.title,
        body=a.body,
        audience=a.audience,
        status=a.status,
        author_name=a.author.full_name,
        published_at=a.published_at,
        updated_at=a.updated_at,
    )


def building_out(b: m.Building) -> s.BuildingOut:
    return s.BuildingOut(
        building_id=b.building_id,
        name=b.name,
        floors=b.floors,
        description=b.description,
        map_x=b.map_x,
        map_y=b.map_y,
        rooms=[room_out(r) for r in b.rooms],
    )


def applicant_out(db: Session, a: m.Applicant) -> s.ApplicantOut:
    return s.ApplicantOut(
        applicant_id=a.applicant_id,
        application_ref=a.application_ref,
        full_name=a.full_name,
        email=a.email,
        dept_id=a.dept_id,
        status=a.status,
        student_id=a.student_id,
        created_at=a.created_at,
        history=[
            s.StatusHistoryOut(status=h.status, changed_by=h.changed_by, changed_at=h.changed_at)
            for h in repo.status_history(db, a.applicant_id)
        ],
    )
