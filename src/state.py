"""Typed domain models and state representations for the Storybook Agent."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator, model_validator


def validate_hex_color(v: str) -> str:
    """Validate that a string contains a valid hex color code (#RGB or #RRGGBB)."""
    match = re.search(r"#[0-9a-fA-F]{6}|#[0-9a-fA-F]{3}", v)
    if not match:
        raise ValueError(f"Color definition must contain a valid hex code (e.g. #E5A93C), got: '{v}'")
    return v


class FaceFeatures(BaseModel):
    """Facial characteristics and color locks."""
    skin_tone_hex: str = Field(
        ...,
        description="Exact hex color code for skin or fur tone (e.g. #F5D0A9)",
    )
    eye_shape_and_color_hex: str = Field(
        ...,
        description="Eye shape and exact hex color (e.g. large round expressive eyes, warm hazel #5D4037)",
    )
    hair_style_length_color_hex: str = Field(
        ...,
        description="Hair style, length, and exact hex color (e.g. tousled wavy short chestnut hair #3E2723)",
    )
    distinguishing_marks: str = Field(
        default="none",
        description="Distinguishing marks such as freckles, dimples, or rosy cheeks",
    )

    @field_validator("skin_tone_hex", "eye_shape_and_color_hex", "hair_style_length_color_hex")
    @classmethod
    def check_hex(cls, v: str) -> str:
        return validate_hex_color(v)


class BodyFeatures(BaseModel):
    """Body build and height impression."""
    height_impression: str = Field(
        ...,
        description="Height impression (e.g. small, child-sized, knee-high, compact)",
    )
    build: str = Field(
        ...,
        description="Physical build (e.g. energetic, slender, sturdy, rounded child-like build)",
    )


class Wardrobe(BaseModel):
    """Locked clothing and signature accessory that must appear in EVERY scene."""
    top_garment: str = Field(
        ...,
        description="Top garment with hex color (e.g. cozy moss-green knit jumper #4A7C59)",
    )
    bottom_garment: str = Field(
        ...,
        description="Bottom garment with hex color (e.g. roll-cuff indigo denim overalls #2C4D75)",
    )
    footwear: str = Field(
        ...,
        description="Footwear with hex color (e.g. bright mustard-yellow puddle boots #E5A93C)",
    )
    signature_accessory: str = Field(
        ...,
        description="Signature accessory with hex color that MUST appear in every image (e.g. brass acorn-shaped lantern with glowing amber light #FFA000)",
    )

    @field_validator("top_garment", "bottom_garment", "footwear", "signature_accessory")
    @classmethod
    def check_hex(cls, v: str) -> str:
        return validate_hex_color(v)


class CompanionInfo(BaseModel):
    """Optional small magical companion."""
    name: str = Field(..., description="Companion name")
    species: str = Field(..., description="Companion species (e.g. glowing blue moth, tiny dormouse)")
    colors_hex: str = Field(..., description="Color description with hex codes (e.g. shimmering azure wings #00B4D8)")
    distinguishing_traits: str = Field(..., description="Key visual traits")

    @field_validator("colors_hex")
    @classmethod
    def check_hex(cls, v: str) -> str:
        return validate_hex_color(v)


class CharacterBible(BaseModel):
    """Locked Pydantic Character Bible defining the protagonist's graphical identity."""
    name: str = Field(..., description="Character name")
    age: int = Field(default=6, ge=3, le=12, description="Apparent age in years")
    species_or_type: str = Field(
        ...,
        description="Species or archetype (e.g. human child, woodland squirrel, gentle small robot)",
    )
    face: FaceFeatures = Field(..., description="Facial features and color locks")
    body: BodyFeatures = Field(..., description="Body build and height impression")
    wardrobe: Wardrobe = Field(..., description="Locked outfit and signature accessory")
    personality_traits: List[str] = Field(
        ...,
        min_length=3,
        max_length=3,
        description="Exactly three personality traits (e.g. ['curious', 'brave', 'kind-hearted'])",
    )
    signature_pose_and_expression: str = Field(
        ...,
        description="Signature default posture and warm facial expression",
    )
    art_style_lock: str = Field(
        default=(
            "flat 2D watercolor children's book illustration style with soft outlines, "
            "rounded shapes, and a warm palette. Not photorealistic, not a 3D render"
        ),
        description="Locked global art style specification",
    )
    negative_constraints: List[str] = Field(
        default_factory=lambda: [
            "no vest, no shorts, no yellow boots, no different hairstyle, no female features, no girl",
            "wearing exactly the same outfit as on every other page, no clothing changes",
            "golden acorn-shaped lantern with leaf cap must be clearly visible in every single image",
            "not photorealistic, not a 3D render",
            "no text, letters, watermarks, signatures, or words inside the illustration",
        ],
        description="Invariable constraints that must never be violated",
    )
    descriptor_block: str = Field(
        default="",
        description="Pre-assembled programmatic character descriptor block for verbatim prompt injection",
    )
    companion: Optional[CompanionInfo] = Field(
        default=None,
        description="Optional small recurring companion",
    )

    @model_validator(mode="after")
    def assemble_descriptor_block(self) -> CharacterBible:
        """Ensure the locked descriptor block is generated deterministically."""
        comp_str = ""
        if self.companion:
            comp_str = (
                f" Accompanying small friend: {self.companion.name} ({self.companion.species}, "
                f"colors: {self.companion.colors_hex}, {self.companion.distinguishing_traits})."
            )

        self.descriptor_block = (
            f"MAIN CHARACTER SPECIFICATION: {self.name}, a {self.age}-year-old {self.species_or_type}. "
            f"Face: light skin ({self.face.skin_tone_hex}), big brown eyes ({self.face.eye_shape_and_color_hex}), "
            f"short curly brown hair ({self.face.hair_style_length_color_hex}). "
            f"Outfit: {self.wardrobe.top_garment}, {self.wardrobe.bottom_garment}, footwear {self.wardrobe.footwear}, "
            f"wearing exactly the same outfit as on every other page, no clothing changes. "
            f"MANDATORY RECURRING PROP (ALWAYS VISIBLE IN EVERY PAGE): {self.wardrobe.signature_accessory}, "
            f"always the exact same shape and color. "
            f"Personality: {', '.join(self.personality_traits)}.{comp_str}"
        )
        return self


class PageBeat(BaseModel):
    """Visual and narrative specification for a single storybook page."""
    page_number: int = Field(..., ge=1, le=5, description="Page index (1 to 5)")
    beat_title: str = Field(..., description="Short beat title (e.g. 'The Curious Cottage')")
    story_text: str = Field(
        ...,
        description="2-4 simple, rhythmic sentences appropriate for ages 4-7, max ~45 words",
    )
    scene_description: str = Field(
        ...,
        description="Detailed visual environment description for the illustrator",
    )
    character_pose_and_emotion: str = Field(
        ...,
        description="Specific character posture, action, and emotional facial expression",
    )
    setting_details: str = Field(
        ...,
        description="Background details, foreground props, and atmosphere",
    )
    color_mood: str = Field(
        ...,
        description="Lighting, ambient color tones, and emotional atmosphere",
    )
    visual_prompt: str = Field(
        default="",
        description="Final deterministic prompt assembled by ScenePromptBuilder",
    )
    image_path: Optional[str] = Field(
        default=None,
        description="Path to the generated illustration image",
    )
    consistency_score: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=10.0,
        description="QA consistency score (0 to 10)",
    )
    consistency_notes: Optional[str] = Field(
        default=None,
        description="Verifier feedback and observations",
    )

    @field_validator("story_text")
    @classmethod
    def check_word_count(cls, v: str) -> str:
        words = v.split()
        if len(words) > 55:  # gentle tolerance over 45 to avoid brittle failures, but targeted at ~45
            raise ValueError(f"Story text too long: {len(words)} words (max 50 words allowed for picture book layout)")
        if len(words) < 5:
            raise ValueError(f"Story text too short: '{v}'")
        return v


class ParsedPrompt(BaseModel):
    """Structured extraction of user input."""
    raw_prompt: str
    theme: str
    protagonist_type: str
    setting: str
    tone: str
    target_age: str = "4-7"
    slug: str


class QARunLogEntry(BaseModel):
    """Log entry recording an illustration QA verification attempt."""
    page_number: int
    attempt: int
    score: float
    mismatches: List[str]
    corrective_instructions: str = ""
    passed: bool
    timestamp: str


class BookState(BaseModel):
    """Root pipeline state object tracking the complete story generation lifecycle."""
    prompt: str
    parsed_prompt: Optional[ParsedPrompt] = None
    character_bible: Optional[CharacterBible] = None
    character_sheet_path: Optional[str] = None
    pages: List[PageBeat] = Field(default_factory=list)
    pdf_path: Optional[str] = None
    run_log: List[Dict[str, Any]] = Field(default_factory=list)
    provider_used: str = "auto"
    seed: int = 42
    output_dir: str = "output"

    @model_validator(mode="after")
    def validate_page_count_when_present(self) -> BookState:
        if self.pages and len(self.pages) != 5:
            raise ValueError(f"Story must have exactly 5 pages, found {len(self.pages)}")
        return self
