from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.dependencies import get_db, get_repository_service, get_sync_service
from app.schemas.sync import SyncRunRead


router = APIRouter(prefix="/api", tags=["sync"])


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/sync/runs", response_model=list[SyncRunRead])
def list_sync_runs(
    db: Session = Depends(get_db),
    repository_service=Depends(get_repository_service),
):
    return repository_service.list_sync_runs(db)


@router.get("/sync/runs/latest", response_model=SyncRunRead | None)
def get_latest_sync_run(
    db: Session = Depends(get_db),
    repository_service=Depends(get_repository_service),
):
    return repository_service.get_latest_sync_run(db)


@router.post("/sync/run", response_model=SyncRunRead)
def run_sync(
    db: Session = Depends(get_db),
    sync_service=Depends(get_sync_service),
):
    try:
        return sync_service.run_sync(db=db, trigger_type="manual")
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
