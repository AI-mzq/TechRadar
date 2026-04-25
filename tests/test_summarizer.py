from __future__ import annotations

import unittest

from app.services.classifier import DirectionMatchResult
from app.services.summarizer import RuleBasedSummarizer


class RuleBasedSummarizerTestCase(unittest.TestCase):
    def test_summarize_with_keywords(self) -> None:
        summarizer = RuleBasedSummarizer()
        summary = summarizer.summarize(
            full_name="example/agent-stack",
            description="Tool-using agent runtime.",
            language="Python",
            stars=1234,
            topics=["agent", "workflow"],
            matches=[
                DirectionMatchResult(
                    slug="agent",
                    name="Agent",
                    score=10,
                    reasons=["topic hit: agent"],
                    keywords_hit=["agent", "workflow"],
                )
            ],
        )

        self.assertIn("Agent", summary.summary_text)
        self.assertIn("Python", summary.summary_text)
        self.assertTrue(summary.keywords_hit)


if __name__ == "__main__":
    unittest.main()
