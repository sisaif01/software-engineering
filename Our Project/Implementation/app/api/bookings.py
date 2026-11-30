"""Rooms and bookings."""
from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models as m
from .. import repositories as repo
from .. import schemas as s
from ..database import get_db
from ..services import bookings as service
from .deps import admin_only, current_user
from .serializers import booking_out, room_out

router = APIRouter(tags=["Rooms and bookings"])


@router.get("/rooms", response_model=list[s.RoomOut])
def list_rooms(type: s.RoomType | None = None, min_capacity: int | None = None, db: Session = Depends(get_db),
               _: m.User = Depends(current_user)):
    return [room_out(r) for r in repo.rooms(db, type, min_capacity)]


@router.get("/rooms/available", response_model=list[s.RoomOut])
def available_rooms(start: datetime, end: datetime, type: s.RoomType | None = None, min_capacity: int | None = None,
                    db: Session = Depends(get_db), _: m.User = Depends(current_user)):
    return [room_out(r) for r in service.available_rooms(db, start, end, type, min_capacity)]


@router.post("/rooms", response_model=s.RoomOut, status_code=201)
def create_room(data: s.RoomIn, db: Session = Depends(get_db), admin: m.User = Depends(admin_only)):
    return room_out(service.create_room(db, admin, data))


@router.post("/bookings", response_model=s.BookingOut, status_code=201)
def create_booking(data: s.BookingIn, db: Session = Depends(get_db), user: m.User = Depends(current_user)):
    return booking_out(service.create_booking(db, user, data))


@router.get("/bookings/me", response_model=list[s.BookingOut])
def my_bookings(db: Session = Depends(get_db), user: m.User = Depends(current_user)):
    return [booking_out(b) for b in repo.bookings(db, user_id=user.user_id)]


@router.get("/bookings", response_model=list[s.BookingOut])
def all_bookings(status: str | None = None, db: Session = Depends(get_db), _: m.User = Depends(admin_only)):
    return [booking_out(b) for b in repo.bookings(db, status=status)]


@router.post("/bookings/{booking_id}/cancel", response_model=s.BookingOut)
def cancel_booking(booking_id: int, db: Session = Depends(get_db), user: m.User = Depends(current_user)):
    return booking_out(service.cancel_booking(db, user, booking_id))


@router.post("/bookings/{booking_id}/decision", response_model=s.BookingOut)
def decide_booking(booking_id: int, data: s.BookingDecision, db: Session = Depends(get_db),
                   admin: m.User = Depends(admin_only)):
    return booking_out(service.decide_booking(db, admin, booking_id, data.approve))
