"""Sign-in, users and departments."""
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from .. import models as m
from .. import repositories as repo
from .. import schemas as s
from ..database import get_db
from ..services import users as service
from .deps import admin_only, current_user
from .serializers import user_out

router = APIRouter(tags=["Authentication and users"])


@router.post("/auth/login", response_model=s.UserOut)
def login(data: s.LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = service.authenticate(db, data.email, data.password)
    request.session.clear()
    request.session["user_id"] = user.user_id
    return user_out(user)


@router.post("/auth/logout", response_model=s.Message)
def logout(request: Request):
    request.session.clear()  # REQ-AUTH-06
    return s.Message(message="Signed out.")


@router.get("/auth/me", response_model=s.UserOut)
def me(user: m.User = Depends(current_user)):
    return user_out(user)


@router.get("/users", response_model=list[s.UserOut])
def list_users(q: str | None = None, role: s.Role | None = None, db: Session = Depends(get_db),
               _: m.User = Depends(admin_only)):
    return [user_out(u) for u in repo.search_users(db, q, role)]


@router.post("/users", response_model=s.UserOut, status_code=201)
def create_user(data: s.UserCreate, db: Session = Depends(get_db), admin: m.User = Depends(admin_only)):
    return user_out(service.create_user(db, data, admin.user_id))


@router.patch("/users/{user_id}", response_model=s.UserOut)
def update_user(user_id: int, data: s.UserUpdate, db: Session = Depends(get_db), admin: m.User = Depends(admin_only)):
    return user_out(service.update_user(db, user_id, data, admin.user_id))


@router.get("/departments", response_model=list[s.DepartmentOut])
def list_departments(db: Session = Depends(get_db), _: m.User = Depends(current_user)):
    return repo.departments(db)


@router.post("/departments", response_model=s.DepartmentOut, status_code=201)
def create_department(data: s.DepartmentIn, db: Session = Depends(get_db), admin: m.User = Depends(admin_only)):
    return service.create_department(db, data, admin.user_id)
