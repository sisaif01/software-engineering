"""TC-ATT: attendance sessions, QR and location check-in, corrections and reports."""
from datetime import datetime, timedelta

import pytest

from app import models as m
from app.security import make_qr_token, qr_window
from conftest import login


@pytest.fixture
def open_session(client, data):
    """Student One is enrolled; Prof Lee opens a session in lab 301 that started 5 minutes ago."""
    login(client, "student1@campus.example.com")
    client.post(f"/api/courses/{data['course'].course_id}/enroll")
    client.post("/api/auth/logout")
    login(client, "prof@campus.example.com")
    now = datetime.now().replace(microsecond=0)
    r = client.post("/api/sessions", json={"course_id": data["course"].course_id, "room_id": data["lab"].room_id,
                                           "start_time": (now - timedelta(minutes=5)).isoformat(),
                                           "end_time": (now + timedelta(hours=1)).isoformat()})
    assert r.status_code == 201, r.text
    session_id = r.json()["session_id"]
    token = client.get(f"/api/sessions/{session_id}/qr").json()["token"]
    client.post("/api/auth/logout")
    return session_id, token


def test_qr_check_in(client, open_session):  # REQ-ATT-03/06
    _, token = open_session
    login(client, "student1@campus.example.com")
    r = client.post("/api/attendance/check-in", json={"token": token})
    assert r.status_code == 201 and r.json()["method"] == "qr" and r.json()["status"] == "present"


def test_duplicate_check_in_blocked(client, open_session):  # REQ-ATT-05
    _, token = open_session
    login(client, "student1@campus.example.com")
    client.post("/api/attendance/check-in", json={"token": token})
    r = client.post("/api/attendance/check-in", json={"token": token})
    assert r.status_code == 409


def test_expired_or_fake_token_rejected(client, open_session, db):  # REQ-ATT-03, SRS 5.2
    session_id, _ = open_session
    secret = db.get(m.ClassSession, session_id).qr_secret
    old = make_qr_token(session_id, secret, qr_window(30) - 5)
    login(client, "student1@campus.example.com")
    for token in (old, f"{session_id}.{qr_window(30)}.forgedsignature0"):
        r = client.post("/api/attendance/check-in", json={"token": token})
        assert r.status_code == 400 and "invalid or has expired" in r.json()["detail"]


def test_student_not_enrolled_cannot_check_in(client, open_session):
    _, token = open_session
    login(client, "student2@campus.example.com")
    assert client.post("/api/attendance/check-in", json={"token": token}).status_code == 403


def test_location_outside_room_rejected(client, open_session):  # REQ-ATT-04
    _, token = open_session
    login(client, "student1@campus.example.com")
    far = client.post("/api/attendance/check-in", json={"token": token, "latitude": 37.5, "longitude": 127.0})
    assert far.status_code == 400 and "outside the classroom" in far.json()["detail"]
    near = client.post("/api/attendance/check-in", json={"token": token, "latitude": 35.0002, "longitude": 126.7001})
    assert near.status_code == 201 and near.json()["method"] == "qr_location"


def test_closed_session_rejects_check_in(client, open_session):
    session_id, token = open_session
    login(client, "prof@campus.example.com")
    client.post(f"/api/sessions/{session_id}/close")
    client.post("/api/auth/logout")
    login(client, "student1@campus.example.com")
    assert client.post("/api/attendance/check-in", json={"token": token}).status_code == 400


def test_manual_mark_and_audited_correction(client, open_session, data, db):  # REQ-ATT-02/09
    session_id, _ = open_session
    login(client, "prof@campus.example.com")
    sid = data["st1"].student_id
    r = client.post(f"/api/sessions/{session_id}/attendance", json={"student_id": sid, "status": "absent"})
    assert r.status_code == 200 and r.json()["status"] == "absent"
    r = client.post(f"/api/sessions/{session_id}/attendance", json={"student_id": sid, "status": "present"})
    assert r.status_code == 400 and "reason" in r.json()["detail"]
    r = client.post(f"/api/sessions/{session_id}/attendance",
                    json={"student_id": sid, "status": "present", "reason": "Arrived; QR scanner failed"})
    assert r.json()["status"] == "present"
    correction = db.query(m.AttendanceCorrection).one()
    assert (correction.old_status, correction.new_status) == ("absent", "present")


def test_other_faculty_cannot_manage_session(client, open_session):
    session_id, _ = open_session
    login(client, "prof2@campus.example.com")
    assert client.get(f"/api/sessions/{session_id}/qr").status_code == 403
    assert client.get(f"/api/sessions/{session_id}/attendance").status_code == 403


def test_reports(client, open_session):  # REQ-ATT-07/08
    session_id, token = open_session
    login(client, "student1@campus.example.com")
    client.post("/api/attendance/check-in", json={"token": token})
    summary = client.get("/api/attendance/me/summary").json()
    assert summary == [{"course_code": "SE301", "course_title": "Software Engineering", "sessions": 1,
                        "attended": 1, "rate_percent": 100.0}]
    client.post("/api/auth/logout")
    login(client, "prof@campus.example.com")
    report = client.get(f"/api/sessions/{session_id}/attendance").json()
    assert [(a["student_name"], a["status"]) for a in report] == [("Student One", "present")]


def test_qr_image_for_classroom_screen(client, open_session):
    session_id, _ = open_session
    login(client, "prof@campus.example.com")
    r = client.get(f"/api/sessions/{session_id}/qr.svg")
    assert r.status_code == 200 and r.headers["content-type"].startswith("image/svg+xml") and b"<svg" in r.content
