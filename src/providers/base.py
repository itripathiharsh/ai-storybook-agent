"""Abstract base interfaces for LLM and Image providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Tuple
from src.state import CharacterBible, PageBeat, ParsedPrompt


class LLMProvider(ABC):
    """Abstract interface for text generation, planning, and vision evaluation."""

    @abstractmethod
    def parse_prompt(self, prompt: str) -> ParsedPrompt:
        """Parse raw user prompt into structured metadata."""
        pass

    @abstractmethod
    def design_character(self, parsed: ParsedPrompt) -> CharacterBible:
        """Create a complete, locked Character Bible."""
        pass

    @abstractmethod
    def plan_story(self, parsed: ParsedPrompt, bible: CharacterBible) -> List[PageBeat]:
        """Generate a 5-page story outline strictly following the picture-book arc."""
        pass

    @abstractmethod
    def verify_consistency(
        self,
        char_sheet_bytes: bytes,
        page_image_bytes: bytes,
        bible: CharacterBible,
        page_num: int,
    ) -> Tuple[float, List[str]]:
        """
        Compare the page image against the reference character sheet.
        Returns:
            Tuple of (score: float 0-10, mismatches: List[str]).
        """
        pass


class ImageProvider(ABC):
    """Abstract interface for character sheet and page image generation."""

    @abstractmethod
    def generate_character_sheet(
        self,
        bible: CharacterBible,
        output_path: str,
        seed: int = 42,
    ) -> str:
        """
        Generate the 3-view character model sheet anchor.
        Returns the saved image file path.
        """
        pass

    @abstractmethod
    def generate_page_image(
        self,
        prompt: str,
        char_sheet_path: str,
        output_path: str,
        seed: int = 42,
        corrective_instructions: str = "",
    ) -> str:
        """
        Generate a page image using the reference sheet and prompt.
        Returns the saved image file path.
        """
        pass
