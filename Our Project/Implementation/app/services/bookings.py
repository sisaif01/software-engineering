"""Room and laboratory booking (REQ-BOOK)."""

from datetime import datetime

from sqlalchemy.orm import Session

from .. import models as m
from .. import repositories as repo
from ..config import settings
from ..errors import Conflict, Forbidden, NotFound, ServiceError
from ..schemas import BookingIn, RoomIn

# Pending and approved bookings both hold the time slot, so two people cannot request the same slot.
HOLDING_STATUSES = ("pending", "approved")


def available_rooms(db: Session, start: datetime, end: datetime, room_type: str | None, min_capacity: int | None) -> list[m.Room]:
    """REQ-BOOK-01/02: rooms that match the filters and are free for the whole period."""
    if end <= start:
        raise ServiceError("The end time must be after the start time.")
    return [
        room
        for room in repo.rooms(db, room_type, min_capacity)
        if not repo.overlapping_bookings(db, room.room_id, start, end, HOLDING_STATUSES)
    ]


def create_booking(db: Session, user: m.User, data: BookingIn, now: datetime | None = None) -> m.Booking:
    """REQ-BOOK-02/03/04/05/06: book a room only if no other booking overlaps."""
    if data.start_time < (now or datetime.now()):
        raise ServiceError("Bookings must start in the future.")
    room = repo.get(db, m.Room, data.room_id)
    if room is None:
        raise NotFound("Room not found.")
    if repo.overlapping_bookings(db, room.room_id, data.start_time, data.end_time, HOLDING_STATUSES):
        raise Conflict(
            f"{room.building.name} {room.room_no} is already booked for part of this time. Please choose another time or room."
        )
    status = "pending" if settings.booking_requires_approval else "approved"
    booking = repo.add(
        db,
        m.Booking(
            room_id=room.room_id,
            user_id=user.user_id,
            start_time=data.start_time,
            end_time=data.end_time,
            purpose=data.purpose,
            status=status,
        ),
    )
    db.commit()  # check and save happen in one transaction (Risk R6 / SRS 5.5)
    return booking


def cancel_booking(db: Session, user: m.User, booking_id: int) -> m.Booking:
    """REQ-BOOK-07: the person who booked, or an administrator, may cancel."""
    booking = repo.get(db, m.Booking, booking_id)
    if booking is None:
        raise NotFound("Booking not found.")
    if booking.user_id != user.user_id and user.role != "admin":
        raise Forbidden("You can only cancel your own bookings.")
    if booking.status not in HOLDING_STATUSES:
        raise ServiceError(f"This booking is already {booking.status}.")
    booking.status = "cancelled"
    db.commit()
    return booking


def decide_booking(db: Session, admin: m.User, booking_id: int, approve: bool) -> m.Booking:
    """Administrators approve or reject pending bookings when approval is switched on."""
    booking = repo.get(db, m.Booking, booking_id)
    if booking is None:
        raise NotFound("Booking not found.")
    if booking.status != "pending":
        raise ServiceError(f"Only pending bookings can be approved or rejected (this one is {booking.status}).")
    if approve and repo.overlapping_bookings(
        db, booking.room_id, booking.start_time, booking.end_time, ("approved",), exclude_id=booking.booking_id
    ):
        raise Conflict("Another approved booking overlaps this time.")
    booking.status = "approved" if approve else "rejected"
    repo.log_action(db, admin.user_id, "approve_booking" if approve else "reject_booking", f"booking {booking_id}")
    db.commit()
    return booking


def create_room(db: Session, admin: m.User, data: RoomIn) -> m.Room:
    building = repo.get(db, m.Building, data.building_id)
    if building is None:
        raise NotFound("Building not found.")
    if any(r.room_no.lower() == data.room_no.lower() for r in building.rooms):
        raise Conflict(f"Room {data.room_no} already exists in {building.name}.")
    room = repo.add(db, m.Room(**data.model_dump()))
    repo.log_action(db, admin.user_id, "create_room", f"{building.name} {data.room_no}")
    db.commit()
    return room
