from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.dependencies import get_db, get_repository_service
from app.schemas.repository import RepositoryDetailRead, RepositoryListResponse


router = APIRouter(prefix="/api/repositories", tags=["repositories"])


@router.get("", response_model=RepositoryListResponse)
def list_repositories(
    request: Request,
    direction: str | None = None,
    sort: str = Query(default="stars"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    repository_service=Depends(get_repository_service),
):
    return repository_service.list_repositories(
        db=db,
        direction_slug=direction,
        sort=sort,
        page=page,
        page_size=page_size,
        base_url=str(request.base_url).rstrip("/"),
    )


@router.get("/{repo_id}", response_model=RepositoryDetailRead)
def get_repository(
    repo_id: int,
    request: Request,
    db: Session = Depends(get_db),
    repository_service=Depends(get_repository_service),
):
    repository = repository_service.get_repository_detail(
        db=db,
        repository_id=repo_id,
        base_url=str(request.base_url).rstrip("/"),
    )
    if repository is None:
        raise HTTPException(status_code=404, detail="Repository not found")
    return repository
