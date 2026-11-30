"""Attendance sessions, QR check-in and reports."""
import io

import qrcode
import qrcode.image.svg
from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from .. import models as m
from .. import schemas as s
from ..database import get_db
from ..services import attendance as service
from .deps import faculty_or_admin, student_only
from .serializers import attendance_out, session_out

router = APIRouter(tags=["Attendance"])


@router.post("/sessions", response_model=s.SessionOut, status_code=201)
def open_session(data: s.SessionIn, db: Session = Depends(get_db), user: m.User = Depends(faculty_or_admin)):
    return session_out(service.open_session(db, user, data))


@router.get("/courses/{course_id}/sessions", response_model=list[s.SessionOut])
def course_sessions(course_id: int, db: Session = Depends(get_db), user: m.User = Depends(faculty_or_admin)):
    return [session_out(cs) for cs in service.sessions_for_course(db, user, course_id)]


@router.post("/sessions/{session_id}/close", response_model=s.SessionOut)
def close_session(session_id: int, db: Session = Depends(get_db), user: m.User = Depends(faculty_or_admin)):
    return session_out(service.close_session(db, user, session_id))


@router.get("/sessions/{session_id}/qr", response_model=s.QrTokenOut)
def qr_token(session_id: int, db: Session = Depends(get_db), user: m.User = Depends(faculty_or_admin)):
    token, expires = service.current_qr_token(db, user, session_id)
    return s.QrTokenOut(session_id=session_id, token=token, expires_in_seconds=expires)


@router.get("/sessions/{session_id}/qr.svg", response_class=Response)
def qr_image(session_id: int, db: Session = Depends(get_db), user: m.User = Depends(faculty_or_admin)):
    """The current token as a QR code image for the classroom screen."""
    token, _ = service.current_qr_token(db, user, session_id)
    buffer = io.BytesIO()
    qrcode.make(token, image_factory=qrcode.image.svg.SvgPathImage, box_size=12, border=2).save(buffer)
    return Response(content=buffer.getvalue(), media_type="image/svg+xml", headers={"Cache-Control": "no-store"})


@router.post("/attendance/check-in", response_model=s.AttendanceOut, status_code=201)
def check_in(data: s.CheckInRequest, db: Session = Depends(get_db), user: m.User = Depends(student_only)):
    return attendance_out(service.check_in(db, user, data))


@router.post("/sessions/{session_id}/attendance", response_model=s.AttendanceOut)
def record_manually(session_id: int, data: s.ManualAttendance, db: Session = Depends(get_db),
                    user: m.User = Depends(faculty_or_admin)):
    return attendance_out(service.record_manually(db, user, session_id, data))


@router.get("/sessions/{session_id}/attendance", response_model=list[s.AttendanceOut])
def session_report(session_id: int, db: Session = Depends(get_db), user: m.User = Depends(faculty_or_admin)):
    return [attendance_out(a) for a in service.session_report(db, user, session_id)]


@router.get("/attendance/me", response_model=list[s.AttendanceOut])
def my_attendance(db: Session = Depends(get_db), user: m.User = Depends(student_only)):
    records, _ = service.my_attendance(db, user)
    return [attendance_out(a) for a in records]


@router.get("/attendance/me/summary", response_model=list[s.AttendanceSummary])
def my_summary(db: Session = Depends(get_db), user: m.User = Depends(student_only)):
    _, summary = service.my_attendance(db, user)
    return summary
