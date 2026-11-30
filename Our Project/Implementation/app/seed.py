"""Load sample data for development and demonstration (never real student records).

Run with:  python -m app.seed
"""

import os
from datetime import datetime, timedelta

from sqlalchemy import select

from . import models as m
from .database import SessionLocal, create_tables
from .security import hash_password

# Set DEMO_PASSWORD on a public server so the documented password cannot be used there.
DEMO_PASSWORD = os.getenv("DEMO_PASSWORD", "Campus2026!")
SEMESTER = "2026-Fall"


def seed() -> None:
    create_tables()
    db = SessionLocal()
    try:
        if db.scalar(select(m.User).limit(1)) is not None:
            print("The database already contains data; nothing was added.")
            return

        cse = m.Department(name="Computer Science and Engineering", head="Prof. Choi")
        biz = m.Department(name="Business Administration", head="Prof. Han")
        db.add_all([cse, biz])
        db.flush()

        def user(email: str, name: str, role: str) -> m.User:
            u = m.User(email=email, full_name=name, role=role, password_hash=hash_password(DEMO_PASSWORD))
            db.add(u)
            db.flush()
            return u

        admin = user("admin@smartcampus.example.com", "Campus Administrator", "admin")
        lee = user("lee@smartcampus.example.com", "Prof. Lee Jihoon", "faculty")
        park = user("park@smartcampus.example.com", "Prof. Park Soyeon", "faculty")
        fac_lee = m.Faculty(user_id=lee.user_id, employee_id="FAC-1001", dept_id=cse.dept_id)
        fac_park = m.Faculty(user_id=park.user_id, employee_id="FAC-1002", dept_id=biz.dept_id)
        db.add_all([fac_lee, fac_park])

        students = []
        for i, name in enumerate(["Kim Minjun", "Choi Seoyeon", "Jung Doyun", "Kang Jiwoo"], start=1):
            u = user(f"student{i}@smartcampus.example.com", name, "student")
            st = m.Student(user_id=u.user_id, student_number=f"2026{i:04d}", dept_id=cse.dept_id if i <= 3 else biz.dept_id)
            db.add(st)
            students.append(st)
        db.flush()

        se = m.Course(
            code="CSE301",
            title="Software Engineering",
            credits=3,
            semester=SEMESTER,
            dept_id=cse.dept_id,
            faculty_id=fac_lee.faculty_id,
            capacity=40,
        )
        dbs = m.Course(
            code="CSE210",
            title="Database Systems",
            credits=3,
            semester=SEMESTER,
            dept_id=cse.dept_id,
            faculty_id=fac_lee.faculty_id,
            capacity=35,
        )
        web = m.Course(
            code="CSE220",
            title="Web Programming",
            credits=3,
            semester=SEMESTER,
            dept_id=cse.dept_id,
            faculty_id=fac_lee.faculty_id,
            capacity=2,
        )
        mgmt = m.Course(
            code="BUS110",
            title="Principles of Management",
            credits=2,
            semester=SEMESTER,
            dept_id=biz.dept_id,
            faculty_id=fac_park.faculty_id,
            capacity=60,
        )
        db.add_all([se, dbs, web, mgmt])
        db.flush()
        for st in students[:3]:
            db.add(m.Enrollment(student_id=st.student_id, course_id=se.course_id, semester=SEMESTER))
        db.add(m.Enrollment(student_id=students[3].student_id, course_id=mgmt.course_id, semester=SEMESTER))

        buildings = [
            (
                "Engineering Hall",
                5,
                "Lecture rooms and computer laboratories.",
                30,
                35,
                [("101", "hall", 120), ("201", "classroom", 40), ("301", "laboratory", 30), ("302", "laboratory", 30)],
            ),
            (
                "Central Library",
                4,
                "Reading rooms, study rooms and the campus archive.",
                60,
                25,
                [("S1", "classroom", 8), ("S2", "classroom", 8)],
            ),
            (
                "Student Center",
                3,
                "Cafeteria, student services and club rooms.",
                50,
                65,
                [("Hall A", "hall", 200), ("C201", "classroom", 25)],
            ),
            ("Administration Building", 6, "Admissions, registrar and finance offices.", 78, 50, [("A101", "office", 10)]),
        ]
        room_301 = None
        for name, floors, desc, x, y, rooms in buildings:
            b = m.Building(name=name, floors=floors, description=desc, map_x=x, map_y=y)
            db.add(b)
            db.flush()
            for no, kind, cap in rooms:
                r = m.Room(building_id=b.building_id, room_no=no, type=kind, capacity=cap)
                db.add(r)
                if name == "Engineering Hall" and no == "301":
                    room_301 = r
        db.flush()

        tomorrow = (datetime.now() + timedelta(days=1)).replace(hour=14, minute=0, second=0, microsecond=0)
        db.add(
            m.Booking(
                room_id=room_301.room_id,
                user_id=lee.user_id,
                start_time=tomorrow,
                end_time=tomorrow + timedelta(hours=2),
                purpose="CSE301 lab session",
                status="approved",
            )
        )
        db.add(
            m.Announcement(
                author_id=lee.user_id,
                title="Sprint demo schedule",
                body="CSE301 teams will present their sprint demos in Engineering Hall 301.",
                audience="students",
                published_at=datetime.now(),
            )
        )
        db.add(
            m.Announcement(
                author_id=park.user_id,
                title="Faculty meeting",
                body="The monthly faculty meeting is in the Administration Building, room A101.",
                audience="faculty",
                published_at=datetime.now(),
            )
        )
        applicant = m.Applicant(
            application_ref=f"APP-{datetime.now().year}-0001",
            full_name="Yoon Hana",
            email="hana.applicant@example.com",
            dept_id=cse.dept_id,
            status="submitted",
        )
        db.add(applicant)
        db.flush()
        db.add(m.ApplicationStatusHistory(applicant_id=applicant.applicant_id, status="submitted", changed_by=admin.user_id))
        db.commit()
        print("Sample data loaded. All demo accounts use the password from DEMO_PASSWORD (default: Campus2026!).")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
