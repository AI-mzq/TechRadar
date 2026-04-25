from __future__ import annotations

import re
from dataclasses import dataclass

from app.seed.tracks import TrackConfig, load_track_configs


@dataclass
class DirectionMatchResult:
    slug: str
    name: str
    score: int
    reasons: list[str]
    keywords_hit: list[str]


def _normalize_text(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", " ", value).strip().lower()


class RepositoryClassifier:
    def __init__(self, track_configs: list[TrackConfig] | None = None) -> None:
        self.track_configs = track_configs or load_track_configs()
        self.track_map = {track.slug: track for track in self.track_configs}

    def classify(
        self,
        *,
        description: str | None,
        topics: list[str],
        readme_excerpt: str | None,
        seed_track_slugs: set[str] | None = None,
    ) -> list[DirectionMatchResult]:
        normalized_description = _normalize_text(description)
        normalized_readme = _normalize_text(readme_excerpt)
        normalized_topics = {_normalize_text(topic) for topic in topics}
        seed_track_slugs = seed_track_slugs or set()

        results: list[DirectionMatchResult] = []

        for track in self.track_configs:
            score = 0
            reasons: list[str] = []
            keywords_hit: list[str] = []

            if track.slug in seed_track_slugs:
                score += 2
                reasons.append("matched via GitHub search track query")

            for keyword in track.topic_keywords:
                normalized_keyword = _normalize_text(keyword)
                if normalized_keyword in normalized_topics:
                    score += 5
                    reasons.append(f"topic hit: {keyword}")
                    keywords_hit.append(keyword)

            for keyword in track.keywords:
                normalized_keyword = _normalize_text(keyword)
                if normalized_keyword and normalized_keyword in normalized_description:
                    score += 3
                    reasons.append(f"description hit: {keyword}")
                    keywords_hit.append(keyword)
                if normalized_keyword and normalized_keyword in normalized_readme:
                    score += 1
                    reasons.append(f"README hit: {keyword}")
                    keywords_hit.append(keyword)

            keywords_hit = sorted(set(keywords_hit))
            reasons = list(dict.fromkeys(reasons))

            if score >= 3 or (track.slug in seed_track_slugs and score > 0):
                results.append(
                    DirectionMatchResult(
                        slug=track.slug,
                        name=track.name,
                        score=score,
                        reasons=reasons,
                        keywords_hit=keywords_hit,
                    )
                )

        if not results and seed_track_slugs:
            for slug in sorted(seed_track_slugs):
                track = self.track_map.get(slug)
                if track is None:
                    continue
                results.append(
                    DirectionMatchResult(
                        slug=track.slug,
                        name=track.name,
                        score=1,
                        reasons=["fallback to search track"],
                        keywords_hit=[],
                    )
                )

        results.sort(key=lambda item: (-item.score, item.slug))
        return results
