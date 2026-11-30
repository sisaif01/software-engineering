"""Application settings, read from environment variables or an .env file (see .env.example)."""
import os
from dataclasses import dataclass, field
from pathlib import Path


def _load_env_file(path: Path) -> None:
    """Read KEY=value lines from .env; real environment variables take priority."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


_load_env_file(Path(__file__).resolve().parent.parent / ".env")


def _bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


@dataclass(frozen=True)
class Settings:
    # PostgreSQL is the production database (SRS 2.4). SQLite can be used for local development and tests.
    database_url: str = field(default_factory=lambda: os.getenv(
        "DATABASE_URL", "postgresql+psycopg://smart_campus:smart_campus@localhost:5432/smart_campus"))
    secret_key: str = field(default_factory=lambda: os.getenv("SECRET_KEY", "change-this-secret-key"))
    session_max_age_seconds: int = field(default_factory=lambda: int(os.getenv("SESSION_MAX_AGE_SECONDS", "28800")))
    https_only_cookies: bool = field(default_factory=lambda: _bool("HTTPS_ONLY_COOKIES", False))

    # Attendance (REQ-ATT-03, REQ-ATT-04)
    qr_interval_seconds: int = field(default_factory=lambda: int(os.getenv("QR_INTERVAL_SECONDS", "30")))
    attendance_require_location: bool = field(default_factory=lambda: _bool("ATTENDANCE_REQUIRE_LOCATION", False))
    attendance_radius_meters: float = field(default_factory=lambda: float(os.getenv("ATTENDANCE_RADIUS_METERS", "150")))

    # Room booking (REQ-BOOK-05): False = bookings are confirmed immediately, True = an administrator approves them
    booking_requires_approval: bool = field(default_factory=lambda: _bool("BOOKING_REQUIRES_APPROVAL", False))


settings = Settings()
