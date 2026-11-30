"""Campus map and facility information (REQ-MAP)."""

from sqlalchemy.orm import Session

from .. import models as m
from .. import repositories as repo
from ..errors import Conflict, NotFound
from ..schemas import BuildingIn


def find_buildings(db: Session, query: str | None) -> list[m.Building]:
    """REQ-MAP-01/02/03: list buildings with their rooms, optionally searching by name."""
    return repo.buildings(db, query)


def save_building(db: Session, admin: m.User, data: BuildingIn, building_id: int | None = None) -> m.Building:
    """REQ-MAP-04: administrators maintain campus locations."""
    same_name = [b for b in repo.buildings(db, None) if b.name.lower() == data.name.lower() and b.building_id != building_id]
    if same_name:
        raise Conflict(f"A building called {data.name} already exists.")
    if building_id is None:
        building = repo.add(db, m.Building(**data.model_dump()))
    else:
        building = repo.get(db, m.Building, building_id)
        if building is None:
            raise NotFound("Building not found.")
        for field, value in data.model_dump().items():
            setattr(building, field, value)
    repo.log_action(db, admin.user_id, "save_building", data.name)
    db.commit()
    return building
