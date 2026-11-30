"""Announcements, campus map and admissions."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models as m
from .. import repositories as repo
from .. import schemas as s
from ..database import get_db
from ..services import admissions, announcements, campus
from .deps import admin_only, current_user, faculty_or_admin
from .serializers import announcement_out, applicant_out, building_out

router = APIRouter()


# ---------- announcements ----------
@router.get("/announcements", response_model=list[s.AnnouncementOut], tags=["Announcements"])
def list_announcements(db: Session = Depends(get_db), user: m.User = Depends(current_user)):
    return [announcement_out(a) for a in announcements.list_for(db, user)]


@router.post("/announcements", response_model=s.AnnouncementOut, status_code=201, tags=["Announcements"])
def publish(data: s.AnnouncementIn, db: Session = Depends(get_db), user: m.User = Depends(faculty_or_admin)):
    return announcement_out(announcements.publish(db, user, data))


@router.patch("/announcements/{announcement_id}", response_model=s.AnnouncementOut, tags=["Announcements"])
def update_announcement(announcement_id: int, data: s.AnnouncementUpdate, db: Session = Depends(get_db),
                        user: m.User = Depends(faculty_or_admin)):
    return announcement_out(announcements.update(db, user, announcement_id, data))


# ---------- campus map ----------
@router.get("/buildings", response_model=list[s.BuildingOut], tags=["Campus map"])
def list_buildings(q: str | None = None, db: Session = Depends(get_db), _: m.User = Depends(current_user)):
    return [building_out(b) for b in campus.find_buildings(db, q)]


@router.post("/buildings", response_model=s.BuildingOut, status_code=201, tags=["Campus map"])
def create_building(data: s.BuildingIn, db: Session = Depends(get_db), admin: m.User = Depends(admin_only)):
    return building_out(campus.save_building(db, admin, data))


@router.put("/buildings/{building_id}", response_model=s.BuildingOut, tags=["Campus map"])
def update_building(building_id: int, data: s.BuildingIn, db: Session = Depends(get_db),
                    admin: m.User = Depends(admin_only)):
    return building_out(campus.save_building(db, admin, data, building_id))


# ---------- admissions ----------
@router.get("/applicants", response_model=list[s.ApplicantOut], tags=["Admissions"])
def list_applicants(status: s.ApplicationStatus | None = None, db: Session = Depends(get_db),
                    _: m.User = Depends(admin_only)):
    return [applicant_out(db, a) for a in repo.applicants(db, status)]


@router.post("/applicants", response_model=s.ApplicantOut, status_code=201, tags=["Admissions"])
def create_applicant(data: s.ApplicantIn, db: Session = Depends(get_db), admin: m.User = Depends(admin_only)):
    return applicant_out(db, admissions.create_applicant(db, admin, data))


@router.post("/applicants/{applicant_id}/status", response_model=s.ApplicantOut, tags=["Admissions"])
def change_status(applicant_id: int, data: s.ApplicantStatusUpdate, db: Session = Depends(get_db),
                  admin: m.User = Depends(admin_only)):
    return applicant_out(db, admissions.change_status(db, admin, applicant_id, data.status))


@router.post("/applicants/{applicant_id}/convert", response_model=s.ApplicantOut, tags=["Admissions"])
def convert(applicant_id: int, data: s.ConvertRequest, db: Session = Depends(get_db),
            admin: m.User = Depends(admin_only)):
    return applicant_out(db, admissions.convert_to_student(db, admin, applicant_id, data.initial_password))
