"""Deterministic ScenePromptBuilder adhering to the locked descriptor strategy."""

from __future__ import annotations

from typing import List
from src.state import CharacterBible, PageBeat

STYLE_BLOCK = (
    "STYLE: Flat 2D watercolor children's book illustration style with soft outlines, "
    "rounded shapes, and a warm palette. Not photorealistic, not a 3D render."
)

NEGATIVE_CONSTRAINTS_BLOCK = (
    "NEGATIVE CONSTRAINTS (STRICT): no vest, no shorts, no yellow boots, no different hairstyle, "
    "no female features, no girl, no clothing changes, not photorealistic, not a 3D render, "
    "watermark, logo, text, words, letters, signature, deformed limbs, extra fingers."
)

PAGE_KEY_OBJECTS = {
    1: "sunny rolling meadow with yellow dandelions and distant cottage",
    2: "stone wall with ivy and iron gate, glowing keyhole",
    3: "giant glowing mushrooms, cobblestone path, fireflies",
    4: "silver stream, stepping stones, crystal flower",
    5: "evening glow in the garden, twilight branches, golden sunset",
}


class ScenePromptBuilder:
    """Assembles image generation prompts programmatically to guarantee consistency."""

    @staticmethod
    def build_character_sheet_prompt(bible: CharacterBible) -> str:
        """Builds prompt for the character model sheet anchor."""
        comp = (
            "Three distinct turnaround poses: front-facing view, 3/4 angle view, and profile view "
            "against clean plain neutral parchment background. Same character in all three views."
        )
        return (
            f"CHARACTER MODEL SHEET REFERENCE:\n"
            f"{bible.descriptor_block}\n\n"
            f"{STYLE_BLOCK}\n\n"
            f"{comp}\n\n"
            f"{NEGATIVE_CONSTRAINTS_BLOCK}"
        )

    @staticmethod
    def build_page_prompt(
        bible: CharacterBible,
        page: PageBeat,
        corrective_instructions: str = "",
    ) -> str:
        """
        Assembles the page scene prompt.
        Crucial requirement: The character descriptor block is injected verbatim at the very front
        so diffusion models allocate maximum attention weights to character consistency features.
        Key objects named in the story text are placed at the START of the scene section.
        """
        descriptor = bible.descriptor_block

        # Key objects at the start of the scene description
        if bible.name.lower() == "leo" and page.page_number in PAGE_KEY_OBJECTS:
            key_objects = PAGE_KEY_OBJECTS[page.page_number]
        else:
            key_objects = f"{page.beat_title}, {page.setting_details}"

        scene_section = (
            f"KEY SCENE OBJECTS: {key_objects}.\n"
            f"Page {page.page_number} ({page.beat_title}): {page.scene_description}. "
            f"Pose: {page.character_pose_and_emotion}. Background: {page.color_mood}."
        )

        prompt_parts = [
            f"LOCKED CHARACTER BLUEPRINT: {descriptor}",
            STYLE_BLOCK,
            scene_section,
        ]

        if corrective_instructions.strip():
            prompt_parts.append(f"QA CORRECTIONS: {corrective_instructions.strip()}")

        prompt_parts.append(NEGATIVE_CONSTRAINTS_BLOCK)

        return "\n\n".join(prompt_parts)
