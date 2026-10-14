"""PromptParser stage: extracts theme, protagonist, setting, tone, and constraints."""

from __future__ import annotations

import logging
from src.providers.base import LLMProvider
from src.state import ParsedPrompt

logger = logging.getLogger("storybook.parser")


class PromptParser:
    """Parses a single story prompt into structured narrative elements."""

    def __init__(self, provider: LLMProvider):
        self.provider = provider

    def parse(self, prompt: str) -> ParsedPrompt:
        logger.info("Parsing user prompt: '%s'", prompt)
        parsed = self.provider.parse_prompt(prompt)
        logger.info(
            "Parsed elements: Protagonist='%s', Setting='%s', Theme='%s', Slug='%s'",
            parsed.protagonist_type,
            parsed.setting,
            parsed.theme,
            parsed.slug,
        )
        return parsed
