# Smart Campus Management System

[![CI](https://github.com/sisaif01/software-engineering/actions/workflows/ci.yml/badge.svg)](https://github.com/sisaif01/software-engineering/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue)
![Database](https://img.shields.io/badge/database-PostgreSQL%2016-336791)
![Tests](https://img.shields.io/badge/tests-41%20passing-brightgreen)

**Team F · Software Engineering Project · Dongshin University, Republic of Korea**

A web platform that brings key university services into one place. Students, faculty and administrators can manage course enrollment, attendance with QR codes, room and laboratory booking, announcements, the campus map and admissions.

> **Status (30 Nov 2026):** Planning, analysis and design complete · Core and extended features implemented and tested (41 / 41 tests passing, checked on every push by GitHub Actions) · Final demonstration **18 Dec 2026**

---

## Contents

1. [Project Overview](#1-project-overview)
2. [Team F](#2-team-f)
3. [Features](#3-features)
4. [System Architecture](#4-system-architecture)
5. [Getting Started](#5-getting-started)
6. [System Diagrams](#6-system-diagrams)
7. [Database](#7-database)
8. [Project Documents](#8-project-documents)
9. [Timeline and Milestones](#9-timeline-and-milestones)
10. [Repository Structure](#10-repository-structure)
11. [Project Status](#11-project-status)
12. [Open Decisions](#12-open-decisions)

---

## 1. Project Overview

**Problem:** Campus services such as attendance, enrollment, room booking and announcements are fragmented and largely manual. Attendance is slow and easy to falsify, enrollments and bookings suffer from duplicates and conflicts, and users lack one reliable place to access campus information.

**Solution:** One secure web platform with role-based access, backed by a PostgreSQL database, that:

- verifies attendance with a **QR code that changes every 30 seconds** (and optionally the student’s location)
- prevents **duplicate enrollments** and **over-full courses**
- prevents **double booking** of rooms and laboratories
- delivers **announcements** to the right audience

## 2. Team F

| Member | Role | Main responsibilities |
|---|---|---|
| Shrestha Sujan | Project Manager | Schedule and task tracking, team meetings, final report and demo |
| Thapa Janak | Documentation Lead | Planning and analysis documents, README, design diagrams, user guide |
| Islam Md Saiful | Backend Lead | Repository owner, application server and REST API, authentication, enrollment and booking logic, code review |
| Yadav Om | Frontend Lead | Web pages and role dashboards, forms, QR scanning screen |
| Rabby Omi Hasan | Database Lead | PostgreSQL schema, sample data, transactions |
| Dhungana Hemkanta | QA / Test Lead | Test cases, sprint testing, bug tracking |

Detailed roles and task ownership: [Staffing Plan](Our%20Project/Planning/Staffing%20Plan/Staffing_Plan.docx) and [RACI Matrix](Our%20Project/Planning/Staffing%20Plan/RACI_Matrix.xlsx).

## 3. Features

The SRS defines **62 functional requirements** across 11 modules ([Requirements](Our%20Project/Analysis/Requirements/Requirements.docx)).

| Phase | Module | What users can do | Status |
|---|---|---|---|
| Core | Sign-in and roles | Sign in, sign out; separate access for students, faculty and administrators | ✅ Implemented |
| Core | Users | Administrators create, search, deactivate and reactivate accounts | ✅ Implemented |
| Core | Courses and enrollment | Course catalog; enroll and leave; no duplicates; capacity limits | ✅ Implemented |
| Core | Attendance | Lecturer opens a session and shows a live QR code; students scan to check in; optional location check; reports and audited corrections | ✅ Implemented |
| Core | Room booking | Search free rooms by time, type and seats; book; cancel; no overlaps; optional approval | ✅ Implemented |
| Extended | Announcements | Publish to everyone, students or faculty; edit and withdraw | ✅ Implemented |
| Extended | Campus map | Buildings on a map, search, room details | ✅ Implemented |
| Extended | Admissions | Applications, review, accept or reject, create the student account | ✅ Implemented |
| Future | Smart library, practical examination, IoT devices, university SSO | Documented as future work | ⏳ Planned |

**Out of scope:** payment processing, biometric attendance, real-time indoor navigation, replacing existing university systems.

## 4. System Architecture

The code follows the **five-layer architecture** from the SRS and the [System Architecture Diagram](Our%20Project/Design/Diagrams/System_Architecture_Diagram.png):

| # | Layer | Responsibility | Code |
|---|---|---|---|
| 1 | **User Interface** | Web screens, dashboards, forms and reports for each role | `frontend/` |
| 2 | **User Communication** | Receives requests, validates input, checks roles, returns JSON | `app/api/`, `app/schemas.py` |
| 3 | **Application / Business Logic** | Enrollment, attendance, booking, announcement and admission rules | `app/services/` |
| 4 | **Information Retrieval / Data Access** | All database queries and transactions | `app/repositories.py` |
| 5 | **System Database** | PostgreSQL tables and constraints | `app/models.py`, `database/schema.sql` |

### Technology

| Component | Choice |
|---|---|
| Database | PostgreSQL (SQLite for local try-out and automated tests) |
| Back end | Python 3.11+, FastAPI, SQLAlchemy |
| Front end | HTML, CSS and JavaScript (no build step) |
| API | REST, JSON over HTTPS; interactive documentation at `/docs` |
| Testing | pytest (41 automated tests) on SQLite and PostgreSQL |
| Code quality | ruff (lint and format) |
| CI | GitHub Actions: lint, tests on Python 3.11–3.13, PostgreSQL 16, Docker build |
| Deployment | Docker / Docker Compose; Render blueprint (`render.yaml`) |
| Version control | GitHub (this repository) |

## 5. Getting Started

```bash
cd "Our Project/Implementation"
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env            # macOS/Linux: cp .env.example .env
python -m app.seed                # sample data
uvicorn app.main:app --reload     # http://localhost:8000
```

**With Docker (includes PostgreSQL):**

```bash
cd "Our Project/Implementation"
docker compose up --build
docker compose exec app python -m app.seed
```

**Online:** the repository includes a [Render](https://render.com) blueprint (`render.yaml`) that creates the web service and a PostgreSQL database in one step: *New → Blueprint →* select this repository.

Full instructions, PostgreSQL setup, demo accounts and settings: [Implementation README](Our%20Project/Implementation/README.md). Run the tests with `pytest`.

## 6. System Diagrams

All diagrams are in [`Our Project/Design/Diagrams`](Our%20Project/Design/Diagrams).

### Use Case Diagram

![Use Case Diagram](Our%20Project/Design/Diagrams/Use_Case_Diagram.png)

**Actors:** Student, Faculty, Admin, IoT Devices. *Mark Attendance* includes *Verify QR Code / Location*; *Book Room / Laboratory* includes *Check Availability*.

### Sequence Diagram

![Sequence Diagram](Our%20Project/Design/Diagrams/Sequence_Diagram.png)

Student registration, course enrollment (successful and *already enrolled*), attendance management and viewing attendance.

### System Architecture Diagram

![System Architecture Diagram](Our%20Project/Design/Diagrams/System_Architecture_Diagram.png)

### ER Diagram

![ER Diagram](Our%20Project/Design/Diagrams/ER_Diagram.jpg)

### Context Diagram

[Context Diagram (PDF)](Our%20Project/Design/Diagrams/Context_Diagram.pdf): the system boundary and its external entities.

## 7. Database

**DBMS:** PostgreSQL · **16 tables** · schema: [`database/schema.sql`](Our%20Project/Implementation/database/schema.sql) · full description: [Database Design](Our%20Project/Design/Database_Design.docx)

| Area | Tables |
|---|---|
| Users | app_user, student, faculty |
| Academic | department, course, enrollment |
| Attendance | class_session, attendance, attendance_correction |
| Facilities | building, room, booking |
| Communication | announcement |
| Admissions | applicant, application_status_history |
| Security | audit_log |

The design builds on the team ER diagram and adds the **app_user, booking, announcement, applicant** and audit tables needed by the core and extended features. Library and IoT tables from the ER diagram belong to the future modules.

**Key rules:** one enrollment per student, course and semester · one attendance record per student and session · no overlapping bookings for the same room · enrollment, attendance and booking writes use transactions · passwords stored only as salted hashes.

## 8. Project Documents

| Document | Description | Location |
|---|---|---|
| **Planning** | | |
| System Request | Business need, requirements, business value, scope, constraints | [System_Request.docx](Our%20Project/Planning/System%20Request/System_Request.docx) |
| Feasibility Study | Technical, operational, economic, schedule and legal feasibility | [Feasibility_Study.docx](Our%20Project/Planning/Feasibility%20Analysis/Feasibility_Study.docx) |
| Staffing Plan | Team roles, responsibilities, structure, communication | [Staffing_Plan.docx](Our%20Project/Planning/Staffing%20Plan/Staffing_Plan.docx) |
| RACI Matrix | Responsible, Accountable, Consulted, Informed for 27 tasks | [RACI_Matrix.xlsx](Our%20Project/Planning/Staffing%20Plan/RACI_Matrix.xlsx) |
| Project Standards | Documentation, file, GitHub, coding, design and testing standards | [Project_Standards.docx](Our%20Project/Planning/Project%20Standards/Project_Standards.docx) |
| Risk Assessment | Risk register with probability, impact, response and owner | [Risk_Assessment.docx](Our%20Project/Planning/Risk%20Assessment/Risk_Assessment.docx) |
| Project Plan | Goals, schedule, milestones, deliverables, working method | [Project_Plan.docx](Our%20Project/Planning/Project%20Management/Project_Plan.docx) |
| Gantt Chart | Task schedule, owners, milestones and meetings | [Gantt_Chart.xlsx](Our%20Project/Planning/Project%20Management/Gantt_Chart.xlsx) · [Gantt_Chart.png](Our%20Project/Planning/Project%20Management/Gantt_Chart.png) |
| Meeting Record | Team meetings and collaboration, weeks 9 – 13 | [Meeting Schedules.docx](Our%20Project/Planning/Project%20Management/Meeting_Notes/Meeting%20Schedules.docx) |
| **Analysis** | | |
| Problem Statement | Current problems, objectives, scope, success criteria | [Problem_Statement.docx](Our%20Project/Analysis/Problem_Statement/Problem_Statement.docx) |
| Requirements | 62 functional and 16 non-functional requirements by module and phase | [Requirements.docx](Our%20Project/Analysis/Requirements/Requirements.docx) |
| SRS v1.0.0 | Full Software Requirements Specification with analysis models | [SRS.docx](Our%20Project/Analysis/SRS/SRS.docx) |
| Requirements Traceability Matrix | Links goals, requirements and use cases | [Smart_Campus_RTM.xlsx](Our%20Project/Analysis/Requirements_Traceability/Smart_Campus_RTM.xlsx) |
| **Design** | | |
| Database Design | All 16 tables, columns, keys and integrity rules | [Database_Design.docx](Our%20Project/Design/Database_Design.docx) |
| API Specification | All 45 REST endpoints, conventions and status codes | [API_Specification.docx](Our%20Project/Design/API_Specification.docx) |
| Diagrams | Use case, sequence, architecture, ER and context diagrams | [Design/Diagrams](Our%20Project/Design/Diagrams) |
| **Implementation** | | |
| Source code and setup | Five-layer FastAPI application, tests, PostgreSQL schema | [Implementation README](Our%20Project/Implementation/README.md) |
| **Testing** | | |
| Test Plan | Approach, environment, entry and exit criteria, defect handling | [Test_Plan.docx](Our%20Project/Testing/Test_Plan.docx) |
| Test Cases | 41 test cases linked to requirement IDs, with results | [Test_Cases.xlsx](Our%20Project/Testing/Test_Cases.xlsx) |
| **Delivery** | | |
| User Guide | How students, faculty and administrators use the system | [User_Guide.docx](Our%20Project/Delivery/User_Guide.docx) |

## 9. Timeline and Milestones

| Phase | Dates | Main work |
|---|---|---|
| Planning and analysis | until 24 Nov | System request, problem statement, feasibility study, requirements, SRS, RTM ✅ |
| Design | 25 – 29 Nov | ER diagram, database design, API specification, frameworks ✅ |
| Sprint 1 | 30 Nov – 6 Dec | Sign-in and roles, user records, courses and enrollment |
| Sprint 2 | 7 – 13 Dec | QR attendance, room and lab booking, dashboards |
| Testing | 14 – 16 Dec | Test cases, bug fixing, security and performance checks |
| Delivery | 17 – 18 Dec | Final report, user guide, slides, **final demo 18 Dec** |

| Milestone | Date |
|---|---|
| M1 Analysis documents complete | 24 Nov ✅ |
| M2 Design approved | 29 Nov ✅ |
| M3 Sprint 1 demo | 6 Dec |
| M4 Sprint 2 demo | 13 Dec |
| M5 Testing complete | 16 Dec |
| M6 Final demonstration | 18 Dec |

Team meetings every **Tuesday 2:00 – 4:00 PM** and **Wednesday 4:00 – 5:00 PM** (in class), each followed by after-class collaboration.

## 10. Repository Structure

```
software-engineering/
├── README.md
├── CONTRIBUTING.md · CHANGELOG.md · SECURITY.md
├── render.yaml                       Render deployment blueprint
├── .github/                          CI workflow, Dependabot, issue and pull request templates
└── Our Project/
    ├── Planning/
    │   ├── System Request/System_Request.docx
    │   ├── Feasibility Analysis/Feasibility_Study.docx
    │   ├── Staffing Plan/              Staffing_Plan.docx, RACI_Matrix.xlsx
    │   ├── Project Standards/Project_Standards.docx
    │   ├── Risk Assessment/Risk_Assessment.docx
    │   └── Project Management/         Project_Plan.docx, Gantt_Chart.xlsx/.png, Meeting_Notes/
    ├── Analysis/
    │   ├── Problem_Statement/Problem_Statement.docx
    │   ├── Requirements/Requirements.docx
    │   ├── SRS/SRS.docx
    │   └── Requirements_Traceability/Smart_Campus_RTM.xlsx
    ├── Design/
    │   ├── Database_Design.docx
    │   ├── API_Specification.docx
    │   └── Diagrams/                   use case, sequence, architecture, ER, context
    ├── Implementation/
    │   ├── app/                        api/, services/, repositories.py, models.py, …
    │   ├── frontend/                   HTML, CSS, JavaScript
    │   ├── database/schema.sql
    │   ├── tests/
    │   ├── Dockerfile · docker-compose.yml · pyproject.toml
    │   └── README.md
    ├── Testing/                        Test_Plan.docx, Test_Cases.xlsx
    └── Delivery/                       User_Guide.docx
```

## 11. Project Status

- [x] System request, problem statement, feasibility study
- [x] Requirements, SRS and traceability matrix
- [x] Project plan, staffing plan, RACI matrix, Gantt chart, standards, risk assessment
- [x] Use case, sequence, architecture, ER and context diagrams
- [x] Database design and API specification
- [x] Core features: sign-in and roles, users, courses and enrollment, QR attendance, room booking
- [x] Extended features: announcements, campus map, admissions
- [x] Automated tests (41 / 41 passing) and test plan
- [x] Continuous integration (GitHub Actions), Docker setup and deployment blueprint
- [x] User guide
- [ ] Team review of the implementation and roles
- [ ] Testing QR scanning on students’ phones
- [ ] Final report and presentation
- [ ] Final demonstration (18 Dec)

## 12. Open Decisions

1. Attendance: QR only (current default) or QR plus location (`ATTENDANCE_REQUIRE_LOCATION`).
2. Room booking: confirmed automatically (current default) or after administrator approval (`BOOKING_REQUIRES_APPROVAL`).
3. Login method: local accounts (implemented) or university single sign-on (future).
4. Whether smart library and practical examination are added in this project or left as future work.

---

*Team F · Dongshin University · 2026*
