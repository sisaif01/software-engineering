"""Admissions (REQ-ADM)."""

from datetime import datetime

from sqlalchemy.orm import Session

from .. import models as m
from .. import repositories as repo
from ..errors import Conflict, NotFound, ServiceError
from ..schemas import ApplicantIn, UserCreate
from .users import create_user

# Allowed status changes; accepted and rejected are final.
NEXT_STATUSES = {
    "submitted": {"under_review", "rejected"},
    "under_review": {"accepted", "rejected"},
    "accepted": set(),
    "rejected": set(),
}


def create_applicant(db: Session, staff: m.User, data: ApplicantIn) -> m.Applicant:
    """REQ-ADM-01: record an applicant with a unique application reference."""
    if data.dept_id is not None and repo.get(db, m.Department, data.dept_id) is None:
        raise NotFound("Department not found.")
    reference = f"APP-{datetime.now().year}-{repo.applicant_count(db) + 1:04d}"
    applicant = repo.add(
        db,
        m.Applicant(
            application_ref=reference,
            full_name=data.full_name,
            email=data.email.lower(),
            dept_id=data.dept_id,
            status="submitted",
        ),
    )
    db.add(m.ApplicationStatusHistory(applicant_id=applicant.applicant_id, status="submitted", changed_by=staff.user_id))
    db.commit()
    return applicant


def change_status(db: Session, staff: m.User, applicant_id: int, status: str) -> m.Applicant:
    """REQ-ADM-02/03: move the application forward and record who changed it and when."""
    applicant = _get(db, applicant_id)
    if status not in NEXT_STATUSES[applicant.status]:
        raise ServiceError(
            f"An application that is {applicant.status.replace('_', ' ')} cannot be changed to {status.replace('_', ' ')}."
        )
    applicant.status = status
    db.add(m.ApplicationStatusHistory(applicant_id=applicant_id, status=status, changed_by=staff.user_id))
    repo.log_action(db, staff.user_id, "application_status", f"{applicant.application_ref} -> {status}")
    db.commit()
    return applicant


def convert_to_student(db: Session, staff: m.User, applicant_id: int, initial_password: str) -> m.Applicant:
    """REQ-ADM-04: create a student account from an accepted application, without duplicates."""
    applicant = _get(db, applicant_id)
    if applicant.status != "accepted":
        raise ServiceError("Only accepted applications can be converted into student accounts.")
    if applicant.student_id is not None:
        raise Conflict("A student account has already been created for this application.")
    number = repo.next_student_number(db, datetime.now().year)
    user = create_user(
        db,
        UserCreate(
            email=applicant.email,
            full_name=applicant.full_name,
            password=initial_password,
            role="student",
            dept_id=applicant.dept_id,
            student_number=number,
        ),
        staff.user_id,
    )
    applicant.student_id = repo.student_for_user(db, user.user_id).student_id
    db.commit()
    return applicant


def history(db: Session, applicant_id: int) -> list[m.ApplicationStatusHistory]:
    return repo.status_history(db, applicant_id)


def _get(db: Session, applicant_id: int) -> m.Applicant:
    applicant = repo.get(db, m.Applicant, applicant_id)
    if applicant is None:
        raise NotFound("Application not found.")
    return applicant
