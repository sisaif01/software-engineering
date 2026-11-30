"""Course management and enrollment (REQ-COURSE)."""
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models as m
from .. import repositories as repo
from ..errors import Conflict, Forbidden, NotFound, ServiceError
from ..schemas import CourseIn, CourseUpdate


def create_course(db: Session, data: CourseIn, created_by: int) -> m.Course:
    """REQ-COURSE-07: authorised staff create courses."""
    if repo.course_by_code(db, data.code):
        raise Conflict(f"Course code {data.code} already exists.")
    if data.faculty_id is not None and repo.get(db, m.Faculty, data.faculty_id) is None:
        raise NotFound("Faculty member not found.")
    course = repo.add(db, m.Course(**data.model_dump(), is_active=True))
    repo.log_action(db, created_by, "create_course", data.code)
    db.commit()
    return course


def update_course(db: Session, course_id: int, data: CourseUpdate, changed_by: int) -> m.Course:
    """REQ-COURSE-07: update, activate or deactivate a course."""
    course = repo.get(db, m.Course, course_id)
    if course is None:
        raise NotFound("Course not found.")
    changes = data.model_dump(exclude_unset=True)
    if "faculty_id" in changes and changes["faculty_id"] is not None and repo.get(db, m.Faculty, changes["faculty_id"]) is None:
        raise NotFound("Faculty member not found.")
    if "capacity" in changes and changes["capacity"] is not None:
        if changes["capacity"] < repo.active_enrollment_count(db, course_id, course.semester):
            raise ServiceError("Capacity cannot be lower than the number of students already enrolled.")
    for field, value in changes.items():
        setattr(course, field, value)
    repo.log_action(db, changed_by, "update_course", f"{course.code}: {', '.join(changes) or 'no changes'}")
    db.commit()
    return course


def enroll(db: Session, user: m.User, course_id: int) -> m.Enrollment:
    """REQ-COURSE-03/04/05/06/08: enroll a student, blocking duplicates and full courses."""
    student = repo.student_for_user(db, user.user_id)
    if student is None:
        raise Forbidden("Only students can enroll in courses.")
    course = repo.get(db, m.Course, course_id)
    if course is None or not course.is_active:
        raise NotFound("This course is not available for enrollment.")

    existing = repo.enrollment(db, student.student_id, course.course_id, course.semester)
    if existing is not None and existing.status == "active":
        raise Conflict(f"You are already enrolled in {course.code} for {course.semester}.")
    if course.capacity is not None and repo.active_enrollment_count(db, course.course_id, course.semester) >= course.capacity:
        raise Conflict(f"{course.code} is full ({course.capacity} students).")

    if existing is not None:  # re-enrolling after dropping keeps one record per student, course and semester
        existing.status = "active"
        enrollment = existing
    else:
        enrollment = m.Enrollment(student_id=student.student_id, course_id=course.course_id,
                                  semester=course.semester, status="active")
        db.add(enrollment)
    try:
        db.commit()  # REQ-COURSE-05, in one transaction
    except IntegrityError:  # two requests at the same moment
        db.rollback()
        raise Conflict(f"You are already enrolled in {course.code} for {course.semester}.")
    db.refresh(enrollment)
    return enrollment


def drop(db: Session, user: m.User, course_id: int) -> None:
    student = repo.student_for_user(db, user.user_id)
    course = repo.get(db, m.Course, course_id)
    if student is None or course is None:
        raise NotFound("Enrollment not found.")
    existing = repo.enrollment(db, student.student_id, course_id, course.semester)
    if existing is None or existing.status != "active":
        raise NotFound("You are not enrolled in this course.")
    existing.status = "dropped"
    db.commit()


def course_students(db: Session, user: m.User, course_id: int) -> list[m.Student]:
    """Faculty see students of their own courses; administrators see all."""
    course = repo.get(db, m.Course, course_id)
    if course is None:
        raise NotFound("Course not found.")
    ensure_teaches(db, user, course)
    return repo.enrolled_students(db, course_id)


def ensure_teaches(db: Session, user: m.User, course: m.Course) -> None:
    if user.role == "admin":
        return
    faculty = repo.faculty_for_user(db, user.user_id)
    if faculty is None or course.faculty_id != faculty.faculty_id:
        raise Forbidden("You can only manage courses assigned to you.")
