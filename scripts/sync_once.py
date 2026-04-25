from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.config import get_settings
from app.db.init_db import initialize_database
from app.db.session import SessionLocal
from app.services.sync_service import SyncService


def main() -> None:
    settings = get_settings()
    initialize_database()

    with SessionLocal() as db:
        sync_service = SyncService(settings)
        sync_run = sync_service.run_sync(db=db, trigger_type="manual")
        print(
            "Sync finished:",
            {
                "id": sync_run.id,
                "status": sync_run.status,
                "fetched": sync_run.total_fetched,
                "upserted": sync_run.total_upserted,
                "classified": sync_run.total_classified,
                "summarized": sync_run.total_summarized,
                "error_message": sync_run.error_message,
            },
        )


if __name__ == "__main__":
    main()
