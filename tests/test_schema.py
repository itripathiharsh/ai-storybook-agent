"""Unit tests for Pydantic schema validation."""

import pytest
from pydantic import ValidationError
from src.state import (
    BodyFeatures,
    CharacterBible,
    FaceFeatures,
    PageBeat,
    Wardrobe,
)


def test_character_bible_valid():
    """Verify valid CharacterBible instantiation and auto descriptor generation."""
    bible = CharacterBible(
        name="Leo",
        age=6,
        species_or_type="human child",
        face=FaceFeatures(
            skin_tone_hex="#F5D0A9",
            eye_shape_and_color_hex="hazel eyes #5D4037",
            hair_style_length_color_hex="chestnut curls #3E2723",
            distinguishing_marks="freckles",
        ),
        body=BodyFeatures(
            height_impression="child-sized",
            build="energetic build",
        ),
        wardrobe=Wardrobe(
            top_garment="moss-green sweater #4A7C59",
            bottom_garment="denim overalls #2C4D75",
            footwear="yellow boots #E5A93C",
            signature_accessory="golden acorn-lantern #FFA000",
        ),
        personality_traits=["curious", "brave", "kind"],
        signature_pose_and_expression="cheerful smile",
    )
    assert bible.name == "Leo"
    assert "#FFA000" in bible.descriptor_block
    assert "#4A7C59" in bible.descriptor_block
    assert "curious, brave, kind" in bible.descriptor_block


def test_character_bible_invalid_hex():
    """Verify that missing hex codes raise validation error."""
    with pytest.raises(ValidationError):
        FaceFeatures(
            skin_tone_hex="plain peach without hex",
            eye_shape_and_color_hex="brown eyes #5D4037",
            hair_style_length_color_hex="black hair #000000",
        )


def test_page_beat_word_count_limits():
    """Verify word count limits on PageBeat story text."""
    # Too short (< 5 words)
    with pytest.raises(ValidationError):
        PageBeat(
            page_number=1,
            beat_title="Short",
            story_text="Too short.",
            scene_description="scene",
            character_pose_and_emotion="pose",
            setting_details="setting",
            color_mood="mood",
        )

    # Valid word count (around 25-40 words)
    valid_text = "Once upon a time in a sunny meadow, Leo found a glowing path that whispered of secrets."
    beat = PageBeat(
        page_number=1,
        beat_title="Valid Beat",
        story_text=valid_text,
        scene_description="scene",
        character_pose_and_emotion="pose",
        setting_details="setting",
        color_mood="mood",
    )
    assert beat.page_number == 1
    assert len(beat.story_text.split()) == 17
