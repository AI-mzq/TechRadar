from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from threading import Lock

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.config import Settings
from app.constants import (
    SYNC_STATUS_FAILED,
    SYNC_STATUS_PARTIAL,
    SYNC_STATUS_RUNNING,
    SYNC_STATUS_SUCCESS,
    SYNC_TRIGGER_MANUAL,
)
from app.db.init_db import seed_directions
from app.models import Direction, Repository, RepositoryDirection, RepositorySummary, SyncRun
from app.seed.tracks import TrackConfig, load_track_configs
from app.services.classifier import DirectionMatchResult, RepositoryClassifier
from app.services.github_client import GitHubClient
from app.services.summarizer import RuleBasedSummarizer


logger = logging.getLogger(__name__)


@dataclass
class RepositoryCandidate:
    raw: dict
    seed_track_slugs: set[str] = field(default_factory=set)
    topics: list[str] = field(default_factory=list)
    readme_excerpt: str = ""


class SyncService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.github_client = GitHubClient(settings)
        self.track_configs: list[TrackConfig] = load_track_configs()
        self.track_map = {track.slug: track for track in self.track_configs}
        self.classifier = RepositoryClassifier(self.track_configs)
        self.summarizer = RuleBasedSummarizer(self.track_configs)
        self._lock = Lock()

    def run_sync(self, db: Session, trigger_type: str = SYNC_TRIGGER_MANUAL) -> SyncRun:
        if not self._lock.acquire(blocking=False):
            raise RuntimeError("A sync task is already running.")

        try:
            seed_directions(db)
            sync_run = SyncRun(
                trigger_type=trigger_type,
                status=SYNC_STATUS_RUNNING,
                started_at=self._now(),
                finished_at=None,
                total_fetched=0,
                total_upserted=0,
                total_classified=0,
                total_summarized=0,
                error_message=None,
            )
            db.add(sync_run)
            db.commit()
            db.refresh(sync_run)

            try:
                candidates, warnings = self._collect_candidates(sync_run)
                direction_by_slug = self._load_directions(db)

                for candidate in candidates.values():
                    warnings.extend(self._enrich_candidate(candidate))
                    repository = self._upsert_repository(db, candidate)
                    matches = self.classifier.classify(
                        description=repository.description,
                        topics=candidate.topics,
                        readme_excerpt=candidate.readme_excerpt,
                        seed_track_slugs=candidate.seed_track_slugs,
                    )
                    self._replace_repository_directions(db, repository, matches, direction_by_slug)
                    self._upsert_summary(db, repository, candidate, matches)
                    sync_run.total_upserted += 1
                    sync_run.total_classified += len(matches)
                    sync_run.total_summarized += 1
                    db.commit()

                sync_run.status = SYNC_STATUS_PARTIAL if warnings else SYNC_STATUS_SUCCESS
                sync_run.finished_at = self._now()
                sync_run.error_message = "\n".join(warnings[:20]) if warnings else None
                db.add(sync_run)
                db.commit()
                db.refresh(sync_run)
                return sync_run
            except Exception as exc:
                logger.exception("Sync failed: %s", exc)
                sync_run.status = SYNC_STATUS_FAILED
                sync_run.finished_at = self._now()
                sync_run.error_message = str(exc)
                db.add(sync_run)
                db.commit()
                db.refresh(sync_run)
                return sync_run
        finally:
            self._lock.release()

    def _collect_candidates(self, sync_run: SyncRun) -> tuple[dict[int, RepositoryCandidate], list[str]]:
        candidates: dict[int, RepositoryCandidate] = {}
        warnings: list[str] = []
        pushed_after = (self._now() - timedelta(days=self.settings.sync_lookback_days)).date().isoformat()

        for track in self.track_configs:
            for query in track.queries:
                effective_query = query
                if "pushed:>" not in query:
                    effective_query = f"{query} pushed:>{pushed_after}"
                for page in range(1, self.settings.github_max_pages_per_track + 1):
                    repositories = self.github_client.search_repositories(effective_query, page)
                    if not repositories:
                        break
                    sync_run.total_fetched += len(repositories)
                    for payload in repositories:
                        github_repo_id = payload.get("id")
                        if github_repo_id is None:
                            logger.warning("Skipped repository without id for track=%s payload=%s", track.slug, payload)
                            warnings.append(f"Skipped invalid repository payload for track={track.slug}")
                            continue
                        candidate = candidates.setdefault(github_repo_id, RepositoryCandidate(raw=payload))
                        candidate.raw = payload
                        candidate.seed_track_slugs.add(track.slug)
                    if len(repositories) < self.settings.github_per_page:
                        break

        return candidates, warnings

    def _enrich_candidate(self, candidate: RepositoryCandidate) -> list[str]:
        warnings: list[str] = []
        full_name = candidate.raw.get("full_name")
        if not full_name:
            warnings.append("Skipped enrichment because repository full_name is missing")
            return warnings

        try:
            candidate.topics = self.github_client.get_topics(full_name)
        except Exception as exc:  # pragma: no cover - safety fallback
            logger.warning("Unexpected topics fetch failure for %s: %s", full_name, exc)
            warnings.append(f"Topics fetch failed for {full_name}")
            candidate.topics = []

        # README 失败不应拖垮整个同步，这里显式降级为空字符串。
        try:
            candidate.readme_excerpt = self.github_client.get_readme_excerpt(
                full_name,
                self.settings.readme_excerpt_max_length,
            )
        except Exception as exc:  # pragma: no cover - safety fallback
            logger.warning("Unexpected README fetch failure for %s: %s", full_name, exc)
            warnings.append(f"README fetch failed for {full_name}")
            candidate.readme_excerpt = ""

        return warnings

    def _upsert_repository(self, db: Session, candidate: RepositoryCandidate) -> Repository:
        payload = candidate.raw
        now = self._now()
        github_repo_id = payload.get("id")
        owner = (payload.get("owner") or {}).get("login") or "unknown"
        name = payload.get("name") or "unknown"
        full_name = payload.get("full_name") or f"{owner}/{name}"
        html_url = payload.get("html_url") or f"https://github.com/{full_name}"
        repository = db.scalar(
            select(Repository)
            .where(Repository.github_repo_id == github_repo_id)
            .options(
                joinedload(Repository.direction_links),
                joinedload(Repository.summary),
            )
        )

        if repository is None:
            repository = Repository(
                github_repo_id=github_repo_id,
                owner=owner,
                name=name,
                full_name=full_name,
                html_url=html_url,
                first_seen_at=now,
                last_seen_at=now,
            )
            db.add(repository)

        # 先查后改的更新策略已经满足 MVP 的 upsert 需求，也更容易读懂和调试。
        repository.owner = owner
        repository.name = name
        repository.full_name = full_name
        repository.html_url = html_url
        repository.description = payload.get("description")
        repository.homepage = payload.get("homepage")
        repository.language = payload.get("language")
        repository.stars = self._safe_int(payload.get("stargazers_count"))
        repository.forks = self._safe_int(payload.get("forks_count"))
        repository.open_issues = self._safe_int(payload.get("open_issues_count"))
        repository.watchers = self._safe_int(payload.get("watchers_count"))
        repository.license_name = (payload.get("license") or {}).get("spdx_id") or (payload.get("license") or {}).get("name")
        repository.topics_json = json.dumps(candidate.topics, ensure_ascii=False)
        repository.readme_excerpt = candidate.readme_excerpt
        repository.is_archived = bool(payload.get("archived"))
        repository.is_fork = bool(payload.get("fork"))
        repository.github_created_at = self._parse_datetime(payload.get("created_at"))
        repository.github_updated_at = self._parse_datetime(payload.get("updated_at"))
        repository.pushed_at = self._parse_datetime(payload.get("pushed_at"))
        repository.last_seen_at = now
        repository.raw_payload_json = json.dumps(payload, ensure_ascii=False)

        db.flush()
        return repository

    def _replace_repository_directions(
        self,
        db: Session,
        repository: Repository,
        matches: list[DirectionMatchResult],
        direction_by_slug: dict[str, Direction],
    ) -> None:
        repository.direction_links.clear()
        db.flush()

        for match in matches:
            direction = direction_by_slug.get(match.slug)
            if direction is None:
                continue
            repository.direction_links.append(
                RepositoryDirection(
                    direction_id=direction.id,
                    match_score=match.score,
                    match_reason="; ".join(match.reasons),
                )
            )
        db.flush()

    def _upsert_summary(
        self,
        db: Session,
        repository: Repository,
        candidate: RepositoryCandidate,
        matches: list[DirectionMatchResult],
    ) -> None:
        result = self.summarizer.summarize(
            full_name=repository.full_name,
            description=repository.description,
            language=repository.language,
            stars=repository.stars,
            topics=candidate.topics,
            matches=matches,
        )
        if repository.summary is None:
            repository.summary = RepositorySummary(
                summary_text=result.summary_text,
                keywords_hit_json=json.dumps(result.keywords_hit, ensure_ascii=False),
                summary_version=self.settings.summary_version,
                generated_at=self._now(),
            )
        else:
            repository.summary.summary_text = result.summary_text
            repository.summary.keywords_hit_json = json.dumps(result.keywords_hit, ensure_ascii=False)
            repository.summary.summary_version = self.settings.summary_version
            repository.summary.generated_at = self._now()
        db.flush()

    def _load_directions(self, db: Session) -> dict[str, Direction]:
        rows = db.scalars(select(Direction)).all()
        return {row.slug: row for row in rows}

    @staticmethod
    def _safe_int(value) -> int:
        try:
            return int(value or 0)
        except (TypeError, ValueError):
            return 0

    @staticmethod
    def _parse_datetime(value: str | None) -> datetime | None:
        if not value:
            return None
        return datetime.fromisoformat(value.replace("Z", "+00:00"))

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)
