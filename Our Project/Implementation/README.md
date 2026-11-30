# Smart Campus Management System – Implementation

Python 3.11+ · FastAPI · SQLAlchemy · PostgreSQL · HTML/CSS/JavaScript

## Folder structure (five-layer architecture)

| Layer | Folder / file | Responsibility |
|---|---|---|
| 1 User Interface | `frontend/` | Login page, role dashboards, forms and reports |
| 2 User Communication | `app/api/`, `app/schemas.py` | REST endpoints, input validation, role checks |
| 3 Business Logic | `app/services/` | SRS rules: enrollment limits, QR attendance, booking conflicts, … |
| 4 Data Access | `app/repositories.py` | All database queries |
| 5 System Database | `app/models.py`, `database/schema.sql` | PostgreSQL tables and constraints |

Other files: `app/config.py` (settings), `app/security.py` (password hashing, QR tokens), `app/seed.py` (sample data), `tests/` (automated tests), `pyproject.toml` (project, test and lint settings), `Dockerfile` and `docker-compose.yml`.

## Setup

```bash
cd "Our Project/Implementation"
python -m venv .venv
.venv\Scripts\activate          # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          # Windows   (macOS/Linux: cp .env.example .env)
```

### Database

**PostgreSQL (project database):**

```bash
createdb smart_campus
psql -d smart_campus -f database/schema.sql
```

Set `DATABASE_URL` in `.env` to your PostgreSQL connection.

**SQLite (quick local try-out):** set `DATABASE_URL=sqlite:///./smart_campus.db` in `.env`. Tables are created automatically.

### Sample data

```bash
python -m app.seed
```

| Role | Email | Password |
|---|---|---|
| Administrator | admin@smartcampus.example.com | Campus2026! |
| Faculty | lee@smartcampus.example.com | Campus2026! |
| Faculty | park@smartcampus.example.com | Campus2026! |
| Student | student1@smartcampus.example.com … student4@smartcampus.example.com | Campus2026! |

These are demonstration accounts only. On a public server set `DEMO_PASSWORD` (see `SECURITY.md`) so the documented password cannot be used.

## Run

```bash
uvicorn app.main:app --reload
```

- Application: http://localhost:8000
- Interactive API documentation: http://localhost:8000/docs

## Run with Docker (PostgreSQL included)

```bash
docker compose up --build
docker compose exec app python -m app.seed
```

Open http://localhost:8000. The database schema is loaded automatically from `database/schema.sql`.

## Test

```bash
pytest
```

Tests call the real API on a fresh temporary SQLite database. To run them on PostgreSQL:

```bash
set TEST_DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/smart_campus_test   # macOS/Linux: export …
pytest
```

Test IDs and requirement links are listed in `Our Project/Testing/Test_Cases.xlsx`. GitHub Actions runs all tests on Python 3.11, 3.12 and 3.13 with SQLite and on PostgreSQL 16 for every push and pull request.

## Code style

```bash
pip install ruff
ruff check .
ruff format .
```

## Deploy

The repository root contains `render.yaml`, a Render blueprint that creates the web service and a free PostgreSQL database. It generates `SECRET_KEY` and `DEMO_PASSWORD` automatically; the demo password is shown in the Render dashboard under the service’s environment settings.

## Configuration

All settings are in `.env` (see `.env.example`):

| Setting | Default | Meaning |
|---|---|---|
| `QR_INTERVAL_SECONDS` | 30 | How often the attendance QR code changes |
| `ATTENDANCE_REQUIRE_LOCATION` | false | Require a location check as well as the QR code |
| `ATTENDANCE_RADIUS_METERS` | 150 | Allowed distance from the room for the location check |
| `BOOKING_REQUIRES_APPROVAL` | false | Whether an administrator must approve room bookings |
| `SESSION_MAX_AGE_SECONDS` | 28800 | Sign-in expiry |
| `HTTPS_ONLY_COOKIES` | false | Set to true in production (HTTPS) |
| `DEMO_PASSWORD` | Campus2026! | Password given to the sample accounts by `python -m app.seed` |
