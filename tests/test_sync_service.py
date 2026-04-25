from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from app.config import Settings
from app.db.base import Base
from app.models import Direction, Repository
from app.services.sync_service import SyncService
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker


class FakeGitHubClient:
    def search_repositories(self, query: str, page: int):
        if page > 1:
            return []
        return [
            {
                "id": 1001,
                "owner": {"login": "openai"},
                "name": "agent-lab",
                "full_name": "openai/agent-lab",
                "html_url": "https://github.com/openai/agent-lab",
                "description": "Agent workflow toolkit",
                "homepage": None,
                "language": "Python",
                "stargazers_count": 100,
                "forks_count": 10,
                "open_issues_count": 2,
                "watchers_count": 100,
                "license": {"spdx_id": "MIT"},
                "archived": False,
                "fork": False,
                "created_at": "2025-01-01T00:00:00Z",
                "updated_at": "2025-01-02T00:00:00Z",
                "pushed_at": "2025-01-03T00:00:00Z",
            }
        ]

    def get_topics(self, full_name: str):
        return ["agent", "workflow"]

    def get_readme_excerpt(self, full_name: str, max_length: int):
        return "This project focuses on agent planning and tool use."


class SyncServiceTestCase(unittest.TestCase):
    def test_run_sync_upserts_repository_and_summary(self) -> None:
        with TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            settings = Settings(
                app_name="Test",
                app_env="test",
                app_host="127.0.0.1",
                app_port=8000,
                log_level="INFO",
                database_url=f"sqlite:///{db_path}",
                github_token=None,
                github_api_base_url="https://api.github.com",
                github_request_timeout=5,
                github_per_page=20,
                github_max_pages_per_track=1,
                sync_interval_minutes=0,
                sync_lookback_days=30,
                readme_excerpt_max_length=500,
                summary_version="v1",
                templates_dir=Path(tmpdir),
                static_dir=Path(tmpdir),
                sync_on_startup=False,
            )

            engine = create_engine(settings.database_url, connect_args={"check_same_thread": False}, future=True)
            Base.metadata.create_all(bind=engine)
            session_local = sessionmaker(bind=engine, class_=Session, autoflush=False, autocommit=False, expire_on_commit=False)

            sync_service = SyncService(settings)
            sync_service.github_client = FakeGitHubClient()

            with session_local() as db:
                db.add(Direction(slug="agent", name="Agent", description="Agent", sort_order=1, is_active=True))
                db.commit()

                sync_run = sync_service.run_sync(db=db)

                self.assertIn(sync_run.status, {"success", "partial"})
                repository = db.scalar(select(Repository).where(Repository.full_name == "openai/agent-lab"))
                self.assertIsNotNone(repository)
                self.assertEqual(repository.stars, 100)
                self.assertIsNotNone(repository.summary)


if __name__ == "__main__":
    unittest.main()
