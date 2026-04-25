from __future__ import annotations

from dataclasses import dataclass

from app.seed.tracks import TrackConfig, load_track_configs
from app.services.classifier import DirectionMatchResult


@dataclass
class SummaryResult:
    summary_text: str
    keywords_hit: list[str]


class RuleBasedSummarizer:
    def __init__(self, track_configs: list[TrackConfig] | None = None) -> None:
        self.track_configs = track_configs or load_track_configs()
        self.track_map = {track.slug: track for track in self.track_configs}

    def summarize(
        self,
        *,
        full_name: str,
        description: str | None,
        language: str | None,
        stars: int,
        topics: list[str],
        matches: list[DirectionMatchResult],
    ) -> SummaryResult:
        primary_match = matches[0] if matches else None
        primary_track = self.track_map.get(primary_match.slug) if primary_match else None

        keyword_pool: list[str] = []
        if primary_match:
            keyword_pool.extend(primary_match.keywords_hit)
        keyword_pool.extend(topic for topic in topics[:5] if topic not in keyword_pool)
        if primary_track:
            keyword_pool.extend(hint for hint in primary_track.summary_hints if hint not in keyword_pool)
        keyword_pool = keyword_pool[:5]

        primary_name = primary_match.name if primary_match else "AI技术"
        capability_text = "、".join(keyword_pool[:3]) if keyword_pool else "仓库描述与 README 中的实现能力"
        language_text = language or "未声明主语言"
        description_text = (description or "").strip()

        summary_parts = [
            f"{full_name} 更偏向于 {primary_name} 方向。",
            f"项目当前重点覆盖 {capability_text}。",
            f"主语言为 {language_text}，当前约 {stars} Stars。",
        ]
        if description_text:
            summary_parts.append(f"仓库简介显示其关注点包括：{description_text[:140]}。")
        if primary_track and primary_track.summary_hints:
            summary_parts.append(f"适合持续跟踪 {primary_track.summary_hints[0]} 相关方案演进。")

        return SummaryResult(
            summary_text=" ".join(summary_parts),
            keywords_hit=keyword_pool,
        )
