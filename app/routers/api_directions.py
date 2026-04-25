from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.dependencies import get_db, get_repository_service
from app.schemas.direction import DirectionWithCountRead
from app.schemas.repository import RepositoryListResponse


router = APIRouter(prefix="/api/directions", tags=["directions"])


@router.get("", response_model=list[DirectionWithCountRead])
def list_directions(
    db: Session = Depends(get_db),
    repository_service=Depends(get_repository_service),
):
    return repository_service.list_directions_with_counts(db)


@router.get("/{slug}/repositories", response_model=RepositoryListResponse)
def list_direction_repositories(
    slug: str,
    request: Request,
    page: int = 1,
    page_size: int = 20,
    sort: str = "stars",
    db: Session = Depends(get_db),
    repository_service=Depends(get_repository_service),
):
    return repository_service.list_repositories(
        db=db,
        direction_slug=slug,
        sort=sort,
        page=page,
        page_size=page_size,
        base_url=str(request.base_url).rstrip("/"),
    )
