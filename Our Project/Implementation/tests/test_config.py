"""TC-SYS: settings read from the environment."""

from app import config


def test_hosting_database_urls_use_psycopg(monkeypatch):
    for given in ("postgres://u:p@db:5432/campus", "postgresql://u:p@db:5432/campus"):
        monkeypatch.setenv("DATABASE_URL", given)
        assert config.Settings().database_url == "postgresql+psycopg://u:p@db:5432/campus"


def test_other_database_urls_unchanged(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///./smart_campus.db")
    assert config.Settings().database_url == "sqlite:///./smart_campus.db"


def test_boolean_settings(monkeypatch):
    monkeypatch.setenv("BOOKING_REQUIRES_APPROVAL", "true")
    monkeypatch.setenv("ATTENDANCE_REQUIRE_LOCATION", "no")
    s = config.Settings()
    assert s.booking_requires_approval is True and s.attendance_require_location is False
