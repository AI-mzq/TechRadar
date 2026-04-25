from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.db.init_db import initialize_database
from app.db.session import SessionLocal
from app.routers import api_directions, api_repositories, api_sync, pages
from app.services.repository_service import RepositoryService
from app.services.scheduler import SyncScheduler
from app.services.sync_service import SyncService


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level, logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    )

    app = FastAPI(title=settings.app_name, version="0.1.0")
    app.state.settings = settings
    app.state.repository_service = RepositoryService()
    app.state.sync_service = SyncService(settings)
    app.state.scheduler = SyncScheduler(app.state.sync_service, settings)

    if settings.static_dir.exists():
        app.mount("/static", StaticFiles(directory=settings.static_dir), name="static")

    app.include_router(pages.router)
    app.include_router(api_directions.router)
    app.include_router(api_repositories.router)
    app.include_router(api_sync.router)

    @app.on_event("startup")
    def on_startup() -> None:
        initialize_database()
        app.state.scheduler.start()
        if settings.sync_on_startup:
            with SessionLocal() as db:
                app.state.sync_service.run_sync(db=db, trigger_type="scheduled")

    @app.on_event("shutdown")
    def on_shutdown() -> None:
        app.state.scheduler.stop()

    return app


app = create_app()
