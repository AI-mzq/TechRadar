from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class RepositorySummary(Base):
    __tablename__ = "repository_summaries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    repository_id: Mapped[int] = mapped_column(ForeignKey("repositories.id", ondelete="CASCADE"), unique=True, index=True)
    summary_text: Mapped[str] = mapped_column(Text)
    keywords_hit_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary_version: Mapped[str] = mapped_column(String(50), default="v1")
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    repository = relationship("Repository", back_populates="summary")
