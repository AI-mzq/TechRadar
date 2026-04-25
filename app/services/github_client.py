from __future__ import annotations

import base64
import logging
import re
from typing import Any

import httpx

from app.config import Settings


logger = logging.getLogger(__name__)


class GitHubClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def _headers(self, *, accept: str = "application/vnd.github+json") -> dict[str, str]:
        headers = {
            "Accept": accept,
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "techradar-mvp",
        }
        if self.settings.github_token:
            headers["Authorization"] = f"Bearer {self.settings.github_token}"
        return headers

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        accept: str = "application/vnd.github+json",
    ) -> httpx.Response | None:
        url = f"{self.settings.github_api_base_url.rstrip('/')}/{path.lstrip('/')}"
        try:
            with httpx.Client(timeout=self.settings.github_request_timeout) as client:
                response = client.request(
                    method,
                    url,
                    params=params,
                    headers=self._headers(accept=accept),
                )
            return response
        except httpx.TimeoutException:
            logger.warning("GitHub request timed out: %s %s params=%s", method, path, params)
            return None
        except httpx.HTTPError as exc:
            logger.warning("GitHub request failed: %s %s error=%s", method, path, exc)
            return None

    def search_repositories(self, query: str, page: int) -> list[dict[str, Any]]:
        response = self._request(
            "GET",
            "/search/repositories",
            params={
                "q": query,
                "sort": "updated",
                "order": "desc",
                "per_page": self.settings.github_per_page,
                "page": page,
            },
        )
        if response is None:
            return []
        try:
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("Failed to parse GitHub search response for query=%s page=%s error=%s", query, page, exc)
            return []
        return payload.get("items", [])

    def get_topics(self, full_name: str) -> list[str]:
        response = self._request("GET", f"/repos/{full_name}/topics")
        if response is None:
            return []
        if response.status_code == 404:
            return []
        try:
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("Failed to load topics for %s: %s", full_name, exc)
            return []
        return payload.get("names", [])

    def get_readme_excerpt(self, full_name: str, max_length: int) -> str:
        response = self._request("GET", f"/repos/{full_name}/readme")
        if response is None:
            return ""
        if response.status_code == 404:
            return ""
        try:
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("Failed to load README for %s: %s", full_name, exc)
            return ""
        content = payload.get("content", "")
        encoding = payload.get("encoding", "")
        if not content or encoding != "base64":
            return ""
        try:
            decoded = base64.b64decode(content).decode("utf-8", errors="ignore")
        except Exception as exc:  # pragma: no cover - defensive fallback
            logger.warning("Failed to decode README for %s: %s", full_name, exc)
            return ""
        cleaned = self._clean_markdown(decoded)
        return cleaned[:max_length].strip()

    @staticmethod
    def _clean_markdown(content: str) -> str:
        content = re.sub(r"```.*?```", " ", content, flags=re.DOTALL)
        content = re.sub(r"`([^`]+)`", r"\1", content)
        content = re.sub(r"!\[[^\]]*\]\([^)]+\)", " ", content)
        content = re.sub(r"\[[^\]]+\]\([^)]+\)", " ", content)
        content = re.sub(r"#+\s*", " ", content)
        content = re.sub(r"[*_>-]", " ", content)
        content = re.sub(r"\s+", " ", content)
        return content.strip()
