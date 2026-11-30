"""TC-COURSE: course catalog and enrollment rules."""

from conftest import login


def test_catalog_shows_active_courses(client, data):  # REQ-COURSE-01/02
    login(client, "student1@campus.example.com")
    courses = client.get("/api/courses", params={"semester": "2026-Fall"}).json()
    assert courses[0]["code"] == "SE301" and courses[0]["faculty_name"] == "Prof Lee"


def test_enroll_success(client, data):  # REQ-COURSE-03/05/06
    login(client, "student1@campus.example.com")
    r = client.post(f"/api/courses/{data['course'].course_id}/enroll")
    assert r.status_code == 201 and r.json()["course_code"] == "SE301"
    assert len(client.get("/api/enrollments/me").json()) == 1


def test_duplicate_enrollment_blocked(client, data):  # REQ-COURSE-04
    login(client, "student1@campus.example.com")
    cid = data["course"].course_id
    client.post(f"/api/courses/{cid}/enroll")
    r = client.post(f"/api/courses/{cid}/enroll")
    assert r.status_code == 409 and "already enrolled" in r.json()["detail"]


def test_capacity_limit(client, data, db):  # REQ-COURSE-08 (capacity is 2)
    from app import models as m
    from app.security import hash_password

    cid = data["course"].course_id
    for email in ("student1@campus.example.com", "student2@campus.example.com"):
        login(client, email)
        assert client.post(f"/api/courses/{cid}/enroll").status_code == 201
        client.post("/api/auth/logout")
    u = m.User(
        email="s3@campus.example.com", full_name="Student Three", role="student", password_hash=hash_password("Password123")
    )
    db.add(u)
    db.flush()
    db.add(m.Student(user_id=u.user_id, student_number="20260003"))
    db.commit()
    login(client, "s3@campus.example.com")
    r = client.post(f"/api/courses/{cid}/enroll")
    assert r.status_code == 409 and "full" in r.json()["detail"]


def test_drop_and_reenroll(client, data):
    login(client, "student1@campus.example.com")
    cid = data["course"].course_id
    client.post(f"/api/courses/{cid}/enroll")
    assert client.delete(f"/api/courses/{cid}/enroll").status_code == 200
    assert client.post(f"/api/courses/{cid}/enroll").status_code == 201


def test_only_students_enroll(client, data):
    login(client, "prof@campus.example.com")
    assert client.post(f"/api/courses/{data['course'].course_id}/enroll").status_code == 403


def test_admin_course_management(client, data):  # REQ-COURSE-07
    login(client, "admin@campus.example.com")
    new = {"code": "DB201", "title": "Databases", "credits": 3, "semester": "2026-Fall", "capacity": 40}
    r = client.post("/api/courses", json=new)
    assert r.status_code == 201
    assert client.post("/api/courses", json=new).status_code == 409
    r = client.patch(f"/api/courses/{r.json()['course_id']}", json={"is_active": False})
    assert r.json()["is_active"] is False


def test_faculty_sees_only_own_course_students(client, data):
    cid = data["course"].course_id
    login(client, "student1@campus.example.com")
    client.post(f"/api/courses/{cid}/enroll")
    client.post("/api/auth/logout")
    login(client, "prof@campus.example.com")
    assert [s["student_number"] for s in client.get(f"/api/courses/{cid}/students").json()] == ["20260001"]
    client.post("/api/auth/logout")
    login(client, "prof2@campus.example.com")
    assert client.get(f"/api/courses/{cid}/students").status_code == 403
