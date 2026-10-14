"""CharacterDesigner stage: produces the locked Pydantic Character Bible."""

from __future__ import annotations

import logging
from src.providers.base import LLMProvider
from src.state import CharacterBible, ParsedPrompt

logger = logging.getLogger("storybook.character")


class CharacterDesigner:
    """Produces the structured, immutable Character Bible before story planning begins."""

    def __init__(self, provider: LLMProvider):
        self.provider = provider

    def design(self, parsed: ParsedPrompt) -> CharacterBible:
        logger.info("Designing character for protagonist type: '%s'", parsed.protagonist_type)
        bible = self.provider.design_character(parsed)
        logger.info(
            "Character Bible created: Name='%s', Age=%d, Signature Accessory='%s'",
            bible.name,
            bible.age,
            bible.wardrobe.signature_accessory,
        )
        return bible
