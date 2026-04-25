from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SyncRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    trigger_type: str
    status: str
    started_at: datetime
    finished_at: datetime | None = None
    total_fetched: int
    total_upserted: int
    total_classified: int
    total_summarized: int
    error_message: str | None = None
