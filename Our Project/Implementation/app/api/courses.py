"""Courses and enrollment."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models as m
from .. import repositories as repo
from .. import schemas as s
from ..database import get_db
from ..services import courses as service
from .deps import admin_only, current_user, faculty_or_admin, student_only
from .serializers import course_out, enrollment_out, student_item

router = APIRouter(tags=["Courses and enrollment"])


@router.get("/courses", response_model=list[s.CourseOut])
def list_courses(semester: str | None = None, include_inactive: bool = False, db: Session = Depends(get_db),
                 user: m.User = Depends(current_user)):
    active_only = not (include_inactive and user.role == "admin")
    return [course_out(db, c) for c in repo.courses(db, semester, active_only)]


@router.get("/courses/teaching", response_model=list[s.CourseOut])
def my_teaching(db: Session = Depends(get_db), user: m.User = Depends(faculty_or_admin)):
    faculty = repo.faculty_for_user(db, user.user_id)
    courses = repo.courses_taught_by(db, faculty.faculty_id) if faculty else repo.courses(db, None, False)
    return [course_out(db, c) for c in courses]


@router.post("/courses", response_model=s.CourseOut, status_code=201)
def create_course(data: s.CourseIn, db: Session = Depends(get_db), admin: m.User = Depends(admin_only)):
    return course_out(db, service.create_course(db, data, admin.user_id))


@router.patch("/courses/{course_id}", response_model=s.CourseOut)
def update_course(course_id: int, data: s.CourseUpdate, db: Session = Depends(get_db),
                  admin: m.User = Depends(admin_only)):
    return course_out(db, service.update_course(db, course_id, data, admin.user_id))


@router.post("/courses/{course_id}/enroll", response_model=s.EnrollmentOut, status_code=201)
def enroll(course_id: int, db: Session = Depends(get_db), user: m.User = Depends(student_only)):
    return enrollment_out(service.enroll(db, user, course_id))


@router.delete("/courses/{course_id}/enroll", response_model=s.Message)
def drop(course_id: int, db: Session = Depends(get_db), user: m.User = Depends(student_only)):
    service.drop(db, user, course_id)
    return s.Message(message="You have left the course.")


@router.get("/enrollments/me", response_model=list[s.EnrollmentOut])
def my_enrollments(db: Session = Depends(get_db), user: m.User = Depends(student_only)):
    student = repo.student_for_user(db, user.user_id)
    return [enrollment_out(e) for e in repo.enrollments_for_student(db, student.student_id)]


@router.get("/courses/{course_id}/students", response_model=list[s.StudentListItem])
def course_students(course_id: int, db: Session = Depends(get_db), user: m.User = Depends(faculty_or_admin)):
    return [student_item(st) for st in service.course_students(db, user, course_id)]
