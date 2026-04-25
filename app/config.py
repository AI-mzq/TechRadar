from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR.parent / ".env"


def _load_env_file() -> None:
    if not ENV_FILE.exists():
        return
    for raw_line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def _get_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _get_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _get_int_with_fallback(names: tuple[str, ...], default: int) -> int:
    for name in names:
        value = os.getenv(name)
        if value is None:
            continue
        try:
            return int(value)
        except ValueError:
            continue
    return default


@dataclass(frozen=True)
class Settings:
    app_name: str
    app_env: str
    app_host: str
    app_port: int
    log_level: str
    database_url: str
    github_token: str | None
    github_api_base_url: str
    github_request_timeout: int
    github_per_page: int
    github_max_pages_per_track: int
    sync_interval_minutes: int
    sync_lookback_days: int
    readme_excerpt_max_length: int
    summary_version: str
    templates_dir: Path
    static_dir: Path
    sync_on_startup: bool


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    _load_env_file()
    return Settings(
        app_name=os.getenv("APP_NAME", "GitHub TechRadar"),
        app_env=os.getenv("APP_ENV", "dev"),
        app_host=os.getenv("APP_HOST", "127.0.0.1"),
        app_port=_get_int("APP_PORT", 8000),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        database_url=os.getenv("DATABASE_URL", "sqlite:///./techradar.db"),
        github_token=os.getenv("GITHUB_TOKEN"),
        github_api_base_url=os.getenv("GITHUB_API_BASE_URL", "https://api.github.com"),
        github_request_timeout=_get_int("GITHUB_REQUEST_TIMEOUT", 20),
        github_per_page=_get_int("GITHUB_PER_PAGE", 20),
        github_max_pages_per_track=_get_int_with_fallback(
            ("GITHUB_MAX_PAGES_PER_TRACK", "GITHUB_MAX_PAGES_PER_DIRECTION"),
            2,
        ),
        sync_interval_minutes=_get_int("SYNC_INTERVAL_MINUTES", 60),
        sync_lookback_days=_get_int("SYNC_LOOKBACK_DAYS", 30),
        readme_excerpt_max_length=_get_int("README_EXCERPT_MAX_LENGTH", 2000),
        summary_version=os.getenv("SUMMARY_VERSION", "v1"),
        templates_dir=BASE_DIR / "templates",
        static_dir=BASE_DIR / "static",
        sync_on_startup=_get_bool("SYNC_ON_STARTUP", False),
    )
