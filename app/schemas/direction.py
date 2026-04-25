from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DirectionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    name: str
    description: str | None = None
    sort_order: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class DirectionWithCountRead(BaseModel):
    id: int
    slug: str
    name: str
    description: str | None = None
    sort_order: int
    is_active: bool
    repository_count: int
