"""Sign-in and user management (REQ-AUTH, REQ-USER)."""

from sqlalchemy.orm import Session

from .. import models as m
from .. import repositories as repo
from ..errors import Conflict, NotFound, ServiceError, Unauthorized
from ..schemas import DepartmentIn, UserCreate, UserUpdate
from ..security import hash_password, verify_password


def authenticate(db: Session, email: str, password: str) -> m.User:
    """REQ-AUTH-04: only active, registered users with the right password may sign in."""
    user = repo.user_by_email(db, email)
    if user is None or not verify_password(password, user.password_hash):
        raise Unauthorized("Incorrect email or password.")
    if not user.is_active:
        raise Unauthorized("This account has been deactivated. Please contact the administrator.")
    return user


def create_user(db: Session, data: UserCreate, created_by: int | None) -> m.User:
    """REQ-AUTH-01/02/03: create a student, faculty or administrator account with unique identifiers."""
    if repo.user_by_email(db, data.email):
        raise Conflict(f"An account with email {data.email} already exists.")
    if data.role == "student" and repo.student_by_number(db, data.student_number):
        raise Conflict(f"Student number {data.student_number} is already registered.")
    if data.role == "faculty" and repo.faculty_by_employee_id(db, data.employee_id):
        raise Conflict(f"Employee ID {data.employee_id} is already registered.")
    if data.dept_id is not None and repo.get(db, m.Department, data.dept_id) is None:
        raise NotFound("Department not found.")

    user = repo.add(
        db,
        m.User(
            email=data.email.lower(),
            full_name=data.full_name,
            role=data.role,
            password_hash=hash_password(data.password),
            is_active=True,
        ),
    )
    if data.role == "student":
        repo.add(db, m.Student(user_id=user.user_id, student_number=data.student_number, dept_id=data.dept_id))
    elif data.role == "faculty":
        repo.add(db, m.Faculty(user_id=user.user_id, employee_id=data.employee_id, dept_id=data.dept_id))
    repo.log_action(db, created_by, "create_user", f"{data.role} {data.email}")
    db.commit()
    db.refresh(user)
    return user


def update_user(db: Session, user_id: int, data: UserUpdate, changed_by: int) -> m.User:
    """REQ-USER-04/05: update permitted fields or deactivate without deleting academic history."""
    user = repo.get(db, m.User, user_id)
    if user is None:
        raise NotFound("User not found.")
    if data.is_active is False and user_id == changed_by:
        raise ServiceError("You cannot deactivate your own account.")
    if data.full_name is not None:
        user.full_name = data.full_name
    if data.dept_id is not None:
        if repo.get(db, m.Department, data.dept_id) is None:
            raise NotFound("Department not found.")
        profile = user.student or user.faculty
        if profile is not None:
            profile.dept_id = data.dept_id
    if data.is_active is not None:
        user.is_active = data.is_active
        repo.log_action(db, changed_by, "activate_user" if data.is_active else "deactivate_user", user.email)
    db.commit()
    db.refresh(user)
    return user


def create_department(db: Session, data: DepartmentIn, created_by: int) -> m.Department:
    if any(d.name.lower() == data.name.lower() for d in repo.departments(db)):
        raise Conflict(f"Department {data.name} already exists.")
    dept = repo.add(db, m.Department(name=data.name, head=data.head))
    repo.log_action(db, created_by, "create_department", data.name)
    db.commit()
    return dept
