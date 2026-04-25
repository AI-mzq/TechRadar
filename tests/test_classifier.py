from __future__ import annotations

import unittest

from app.constants import TRACK_SLUG_AGENT
from app.services.classifier import RepositoryClassifier


class RepositoryClassifierTestCase(unittest.TestCase):
    def test_classify_agent_repository(self) -> None:
        classifier = RepositoryClassifier()

        matches = classifier.classify(
            description="An agent framework for planning, workflow automation and tool use.",
            topics=["agent", "workflow", "llm"],
            readme_excerpt="Supports tool use and autonomous task planning.",
            seed_track_slugs={TRACK_SLUG_AGENT},
        )

        self.assertTrue(matches)
        self.assertEqual(matches[0].slug, TRACK_SLUG_AGENT)
        self.assertGreaterEqual(matches[0].score, 3)


if __name__ == "__main__":
    unittest.main()
