from __future__ import annotations

import json
from typing import Any

from sqlalchemy import Select, desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.constants import (
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE,
    REPOSITORY_SORT_LAST_SEEN_AT,
    REPOSITORY_SORT_PUSHED_AT,
    REPOSITORY_SORT_STARS,
)
from app.models import Direction, Repository, RepositoryDirection, SyncRun
from app.schemas.direction import DirectionWithCountRead
from app.schemas.repository import (
    RepositoryDetailRead,
    RepositoryDirectionRead,
    RepositoryListItemRead,
    RepositoryListResponse,
    RepositorySummaryRead,
)


class RepositoryService:
    def list_directions_with_counts(self, db: Session) -> list[DirectionWithCountRead]:
        stmt = (
            select(
                Direction.id,
                Direction.slug,
                Direction.name,
                Direction.description,
                Direction.sort_order,
                Direction.is_active,
                func.count(RepositoryDirection.id).label("repository_count"),
            )
            .outerjoin(RepositoryDirection, RepositoryDirection.direction_id == Direction.id)
            .group_by(Direction.id)
            .order_by(Direction.sort_order.asc(), Direction.id.asc())
        )
        rows = db.execute(stmt).all()
        return [
            DirectionWithCountRead(
                id=row.id,
                slug=row.slug,
                name=row.name,
                description=row.description,
                sort_order=row.sort_order,
                is_active=row.is_active,
                repository_count=row.repository_count,
            )
            for row in rows
        ]

    def list_repositories(
        self,
        db: Session,
        *,
        direction_slug: str | None = None,
        sort: str = REPOSITORY_SORT_STARS,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
        base_url: str = "",
    ) -> RepositoryListResponse:
        page = max(page, 1)
        page_size = min(max(page_size, 1), MAX_PAGE_SIZE)

        stmt: Select[Any] = select(Repository).options(
            joinedload(Repository.direction_links).joinedload(RepositoryDirection.direction),
        )
        count_stmt = select(func.count(Repository.id))

        if direction_slug:
            stmt = (
                stmt.join(Repository.direction_links)
                .join(RepositoryDirection.direction)
                .where(Direction.slug == direction_slug)
            )
            count_stmt = (
                count_stmt.select_from(Repository)
                .join(Repository.direction_links)
                .join(RepositoryDirection.direction)
                .where(Direction.slug == direction_slug)
            )
            stmt = stmt.distinct()

        stmt = stmt.order_by(*self._repository_order(sort))
        stmt = stmt.offset((page - 1) * page_size).limit(page_size)
        repositories = db.scalars(stmt).unique().all()
        total = db.scalar(count_stmt) or 0

        items = [
            RepositoryListItemRead(
                id=repository.id,
                full_name=repository.full_name,
                owner=repository.owner,
                name=repository.name,
                html_url=repository.html_url,
                description=repository.description,
                language=repository.language,
                stars=repository.stars,
                forks=repository.forks,
                pushed_at=repository.pushed_at,
                last_seen_at=repository.last_seen_at,
                detail_url=f"{base_url}/api/repositories/{repository.id}" if base_url else f"/api/repositories/{repository.id}",
                directions=[link.direction.name for link in repository.direction_links],
            )
            for repository in repositories
        ]
        return RepositoryListResponse(items=items, total=total, page=page, page_size=page_size)

    def get_repository_detail(self, db: Session, repository_id: int, *, base_url: str = "") -> RepositoryDetailRead | None:
        stmt = (
            select(Repository)
            .where(Repository.id == repository_id)
            .options(
                joinedload(Repository.direction_links).joinedload(RepositoryDirection.direction),
                joinedload(Repository.summary),
            )
        )
        repository = db.scalar(stmt)
        if repository is None:
            return None

        summary = None
        if repository.summary is not None:
            keywords_hit = []
            if repository.summary.keywords_hit_json:
                try:
                    keywords_hit = json.loads(repository.summary.keywords_hit_json)
                except json.JSONDecodeError:
                    keywords_hit = []
            summary = RepositorySummaryRead(
                summary_text=repository.summary.summary_text,
                keywords_hit=keywords_hit,
                summary_version=repository.summary.summary_version,
                generated_at=repository.summary.generated_at,
            )

        topics = []
        if repository.topics_json:
            try:
                topics = json.loads(repository.topics_json)
            except json.JSONDecodeError:
                topics = []

        return RepositoryDetailRead(
            id=repository.id,
            github_repo_id=repository.github_repo_id,
            owner=repository.owner,
            name=repository.name,
            full_name=repository.full_name,
            html_url=repository.html_url,
            description=repository.description,
            homepage=repository.homepage,
            language=repository.language,
            stars=repository.stars,
            forks=repository.forks,
            open_issues=repository.open_issues,
            watchers=repository.watchers,
            license_name=repository.license_name,
            topics=topics,
            readme_excerpt=repository.readme_excerpt,
            is_archived=repository.is_archived,
            is_fork=repository.is_fork,
            github_created_at=repository.github_created_at,
            github_updated_at=repository.github_updated_at,
            pushed_at=repository.pushed_at,
            first_seen_at=repository.first_seen_at,
            last_seen_at=repository.last_seen_at,
            directions=[
                RepositoryDirectionRead(
                    id=link.direction.id,
                    slug=link.direction.slug,
                    name=link.direction.name,
                    match_score=link.match_score,
                    match_reason=link.match_reason,
                )
                for link in sorted(repository.direction_links, key=lambda item: (-item.match_score, item.direction.slug))
            ],
            summary=summary,
        )

    def list_sync_runs(self, db: Session, limit: int = 20):
        stmt = select(SyncRun).order_by(desc(SyncRun.started_at)).limit(limit)
        return db.scalars(stmt).all()

    def get_latest_sync_run(self, db: Session):
        stmt = select(SyncRun).order_by(desc(SyncRun.started_at)).limit(1)
        return db.scalar(stmt)

    @staticmethod
    def _repository_order(sort: str):
        if sort == REPOSITORY_SORT_PUSHED_AT:
            return (desc(Repository.pushed_at), desc(Repository.stars))
        if sort == REPOSITORY_SORT_LAST_SEEN_AT:
            return (desc(Repository.last_seen_at), desc(Repository.stars))
        return (desc(Repository.stars), desc(Repository.pushed_at))
