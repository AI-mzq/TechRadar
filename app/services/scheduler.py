from __future__ import annotations

import logging
from threading import Event, Thread

from app.config import Settings
from app.constants import SYNC_TRIGGER_SCHEDULED
from app.db.session import SessionLocal


logger = logging.getLogger(__name__)


class SyncScheduler:
    def __init__(self, sync_service, settings: Settings) -> None:
        self.sync_service = sync_service
        self.settings = settings
        self._stop_event = Event()
        self._thread: Thread | None = None

    def start(self) -> None:
        interval_minutes = self.settings.sync_interval_minutes or 0
        if interval_minutes <= 0 or self._thread is not None:
            return
        self._stop_event.clear()
        self._thread = Thread(target=self._loop, name="sync-scheduler", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._thread is None:
            return
        self._stop_event.set()
        self._thread.join(timeout=5)
        self._thread = None

    def _loop(self) -> None:
        interval_seconds = max(self.settings.sync_interval_minutes or 0, 0) * 60
        while not self._stop_event.wait(timeout=interval_seconds):
            try:
                with SessionLocal() as db:
                    self.sync_service.run_sync(db=db, trigger_type=SYNC_TRIGGER_SCHEDULED)
            except RuntimeError:
                logger.info("Skipped scheduled sync because another sync is already running.")
            except Exception:  # pragma: no cover - scheduler safety
                logger.exception("Scheduled sync failed.")
