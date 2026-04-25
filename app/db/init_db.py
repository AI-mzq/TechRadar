from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import Direction
from app.seed.tracks import load_track_configs


def seed_directions(db: Session) -> None:
    existing_slugs = {
        slug
        for slug in db.scalars(select(Direction.slug)).all()
    }

    for index, track in enumerate(load_track_configs(), start=1):
        if track.slug in existing_slugs:
            continue
        db.add(
            Direction(
                slug=track.slug,
                name=track.name,
                description=track.description,
                sort_order=index,
                is_active=True,
            )
        )
    db.commit()


def initialize_database() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_directions(db)
