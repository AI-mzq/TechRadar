from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class RepositoryDirectionRead(BaseModel):
    id: int
    slug: str
    name: str
    match_score: int
    match_reason: str | None = None


class RepositorySummaryRead(BaseModel):
    summary_text: str
    keywords_hit: list[str]
    summary_version: str
    generated_at: datetime | None = None


class RepositoryListItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    owner: str
    name: str
    html_url: str
    description: str | None = None
    language: str | None = None
    stars: int
    forks: int
    pushed_at: datetime | None = None
    last_seen_at: datetime
    detail_url: str
    directions: list[str]


class RepositoryDetailRead(BaseModel):
    id: int
    github_repo_id: int
    owner: str
    name: str
    full_name: str
    html_url: str
    description: str | None = None
    homepage: str | None = None
    language: str | None = None
    stars: int
    forks: int
    open_issues: int
    watchers: int
    license_name: str | None = None
    topics: list[str]
    readme_excerpt: str | None = None
    is_archived: bool
    is_fork: bool
    github_created_at: datetime | None = None
    github_updated_at: datetime | None = None
    pushed_at: datetime | None = None
    first_seen_at: datetime
    last_seen_at: datetime
    directions: list[RepositoryDirectionRead]
    summary: RepositorySummaryRead | None = None


class RepositoryListResponse(BaseModel):
    items: list[RepositoryListItemRead]
    total: int
    page: int
    page_size: int
