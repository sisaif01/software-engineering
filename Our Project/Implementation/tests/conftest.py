"""Test set-up: every test runs against a fresh database through the real API.

The tests use a temporary SQLite file by default. Set TEST_DATABASE_URL to run them on PostgreSQL,
for example: TEST_DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/smart_campus_test
"""

import os
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

_DB_FILE = Path(tempfile.gettempdir()) / "smart_campus_test.db"
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", f"sqlite:///{_DB_FILE.as_posix()}")
os.environ["SECRET_KEY"] = "test-secret"

import pytest
from fastapi.testclient import TestClient

from app import models as m
from app.database import Base, SessionLocal, engine
from app.main import app
from app.security import hash_password

PASSWORD = "Password123"


@pytest.fixture(autouse=True)
def fresh_database():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture
def data(db):
    """A small campus: one admin, two faculty, two students, a course, a building with rooms."""
    dept = m.Department(name="Computer Engineering", head="Dr. Kim")
    db.add(dept)
    db.flush()

    def user(email, name, role):
        u = m.User(email=email, full_name=name, role=role, password_hash=hash_password(PASSWORD), is_active=True)
        db.add(u)
        db.flush()
        return u

    admin = user("admin@campus.example.com", "Admin User", "admin")
    prof = user("prof@campus.example.com", "Prof Lee", "faculty")
    other_prof = user("prof2@campus.example.com", "Prof Park", "faculty")
    s1 = user("student1@campus.example.com", "Student One", "student")
    s2 = user("student2@campus.example.com", "Student Two", "student")
    prof_f = m.Faculty(user_id=prof.user_id, employee_id="F001", dept_id=dept.dept_id)
    other_f = m.Faculty(user_id=other_prof.user_id, employee_id="F002", dept_id=dept.dept_id)
    st1 = m.Student(user_id=s1.user_id, student_number="20260001", dept_id=dept.dept_id)
    st2 = m.Student(user_id=s2.user_id, student_number="20260002", dept_id=dept.dept_id)
    db.add_all([prof_f, other_f, st1, st2])
    db.flush()
    course = m.Course(
        code="SE301",
        title="Software Engineering",
        credits=3,
        semester="2026-Fall",
        dept_id=dept.dept_id,
        faculty_id=prof_f.faculty_id,
        capacity=2,
        is_active=True,
    )
    building = m.Building(name="Engineering Hall", floors=4, description="Labs and lecture rooms", map_x=40, map_y=30)
    db.add_all([course, building])
    db.flush()
    lab = m.Room(building_id=building.building_id, room_no="301", type="laboratory", capacity=30, latitude=35.0, longitude=126.7)
    hall = m.Room(building_id=building.building_id, room_no="101", type="hall", capacity=120)
    db.add_all([lab, hall])
    db.commit()
    return {
        "dept": dept,
        "admin": admin,
        "prof": prof,
        "other_prof": other_prof,
        "s1": s1,
        "s2": s2,
        "st1": st1,
        "st2": st2,
        "course": course,
        "building": building,
        "lab": lab,
        "hall": hall,
    }


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def login(client: TestClient, email: str, password: str = PASSWORD):
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response


def soon(hours: float = 24) -> datetime:
    return (datetime.now() + timedelta(hours=hours)).replace(microsecond=0)
