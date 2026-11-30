"""TC-BOOK: room and laboratory booking."""
import dataclasses
from datetime import timedelta

from app import config
from app.services import bookings as booking_service
from conftest import login, soon


def book(client, room_id, start, hours=2, purpose="Group project meeting"):
    end = start + timedelta(hours=hours)
    return client.post("/api/bookings", json={"room_id": room_id, "start_time": start.isoformat(),
                                              "end_time": end.isoformat(), "purpose": purpose})


def test_booking_confirmed(client, data):  # REQ-BOOK-04/06
    login(client, "student1@campus.example.com")
    r = book(client, data["lab"].room_id, soon())
    assert r.status_code == 201 and r.json()["status"] == "approved"
    assert r.json()["room_label"] == "Engineering Hall 301"


def test_overlapping_booking_blocked(client, data):  # REQ-BOOK-02/03
    start = soon()
    login(client, "student1@campus.example.com")
    assert book(client, data["lab"].room_id, start).status_code == 201
    client.post("/api/auth/logout")
    login(client, "student2@campus.example.com")
    overlap = book(client, data["lab"].room_id, start + timedelta(hours=1))
    assert overlap.status_code == 409 and "already booked" in overlap.json()["detail"]
    after = book(client, data["lab"].room_id, start + timedelta(hours=2))
    assert after.status_code == 201  # starts exactly when the first ends


def test_availability_search(client, data):  # REQ-BOOK-01
    start = soon()
    login(client, "student1@campus.example.com")
    book(client, data["lab"].room_id, start)
    end = start + timedelta(hours=1)
    free = client.get("/api/rooms/available", params={"start": start.isoformat(), "end": end.isoformat()}).json()
    assert [r["room_no"] for r in free] == ["101"]
    labs = client.get("/api/rooms", params={"type": "laboratory"}).json()
    assert [r["room_no"] for r in labs] == ["301"]


def test_past_and_invalid_times_rejected(client, data):
    login(client, "student1@campus.example.com")
    assert book(client, data["lab"].room_id, soon(-5)).status_code == 400
    assert book(client, data["lab"].room_id, soon(), hours=-1).status_code == 422


def test_cancel_own_booking_only(client, data):  # REQ-BOOK-07
    login(client, "student1@campus.example.com")
    bid = book(client, data["lab"].room_id, soon()).json()["booking_id"]
    client.post("/api/auth/logout")
    login(client, "student2@campus.example.com")
    assert client.post(f"/api/bookings/{bid}/cancel").status_code == 403
    client.post("/api/auth/logout")
    login(client, "student1@campus.example.com")
    assert client.post(f"/api/bookings/{bid}/cancel").json()["status"] == "cancelled"
    assert book(client, data["lab"].room_id, soon()).status_code == 201  # slot is free again


def test_approval_workflow(client, data, monkeypatch):  # REQ-BOOK-05
    monkeypatch.setattr(booking_service, "settings", dataclasses.replace(config.settings, booking_requires_approval=True))
    login(client, "student1@campus.example.com")
    r = book(client, data["lab"].room_id, soon())
    assert r.json()["status"] == "pending"
    client.post("/api/auth/logout")
    login(client, "admin@campus.example.com")
    decided = client.post(f"/api/bookings/{r.json()['booking_id']}/decision", json={"approve": True})
    assert decided.json()["status"] == "approved"
