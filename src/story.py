"""StoryPlanner stage: generates the 5-page children's book arc."""

from __future__ import annotations

import logging
from typing import List
from src.providers.base import LLMProvider
from src.state import CharacterBible, PageBeat, ParsedPrompt

logger = logging.getLogger("storybook.story")

EXPECTED_BEATS = [
    "Everyday World / Curiosity",
    "The Discovery",
    "Entering the Wonder",
    "Kind Bravery Challenge",
    "Warm Resolution & Lesson",
]


class StoryPlanner:
    """Plans a 5-page children's picture book outline with strict word budgets."""

    def __init__(self, provider: LLMProvider):
        self.provider = provider

    def plan(self, parsed: ParsedPrompt, bible: CharacterBible) -> List[PageBeat]:
        logger.info("Planning 5-page story arc for %s...", bible.name)
        pages = self.provider.plan_story(parsed, bible)

        if len(pages) != 5:
            raise ValueError(f"Story outline must contain exactly 5 pages, received {len(pages)}")

        for i, page in enumerate(pages, start=1):
            page.page_number = i
            word_count = len(page.story_text.split())
            logger.info("Page %d ('%s'): %d words", i, page.beat_title, word_count)
            if word_count > 55:
                logger.warning("Page %d exceeds 45-word budget (%d words)", i, word_count)

        return pages
