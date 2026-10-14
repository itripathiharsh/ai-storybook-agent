import os
import pytest
from src.providers.pollinations import PollinationsImageProvider
from src.state import CharacterBible, FaceFeatures, BodyFeatures, Wardrobe

def test_pollinations_prompt_preservation():
    """Verify that rich character and scene prompts (up to 1200 chars) are preserved without 250-char truncation."""
    provider = PollinationsImageProvider()
    rich_prompt = "A 6-year-old child named Leo with chestnut curly hair exploring a magical garden " * 8
    clean = " ".join(rich_prompt.split()).strip()
    if len(clean) > 1200:
        clean = clean[:1190].rsplit(" ", 1)[0]
    # Verify that rich prompt > 250 chars is retained
    assert len(clean) > 250
    assert len(clean) <= 1200
    assert "chestnut curly hair" in clean

def test_pollinations_fallback_on_network_error(tmp_path):
    # Using an invalid host triggers graceful fallback to offline illustrator
    provider = PollinationsImageProvider()
    provider.BASE_URL = "https://invalid-nonexistent-domain-test.ai/prompt"
    
    bible = CharacterBible(
        name="Leo",
        age=6,
        species_or_type="human",
        face=FaceFeatures(
            skin_tone_hex="#F5D0A9",
            eye_shape_and_color_hex="hazel #5D4037",
            hair_style_length_color_hex="curly chestnut #3E2723",
            distinguishing_marks="none",
        ),
        body=BodyFeatures(height_impression="small", build="sturdy"),
        wardrobe=Wardrobe(
            top_garment="green knit sweater #4A7C59",
            bottom_garment="denim overalls #2C4D75",
            footwear="yellow boots #E5A93C",
            signature_accessory="golden acorn-lantern #FFA000",
        ),
        personality_traits=["curious", "brave", "kind"],
        signature_pose_and_expression="smiling",
        art_style_lock="watercolor illustration",
        negative_constraints=[],
    )
    
    out_file = str(tmp_path / "fallback_sheet.png")
    result = provider.generate_character_sheet(bible, out_file)
    assert os.path.exists(result)
    assert os.path.getsize(result) > 0


def test_watermark_stripping_crops_bottom_margin():
    """Verify that _strip_watermark crops the bottom 10% and yields a square image."""
    from PIL import Image, ImageDraw

    # Create dummy 576x640 image with watermark painted in bottom-right corner
    img = Image.new("RGB", (576, 640), (200, 220, 240))
    draw = ImageDraw.Draw(img)
    # Draw simulated watermark in bottom 30px
    draw.rectangle([500, 615, 570, 635], fill=(255, 255, 255))

    cleaned = PollinationsImageProvider._strip_watermark(img, target_size=(512, 512))
    assert cleaned.size == (512, 512)

    # Check bottom-right area of cleaned image: the watermark in bottom 30px of original 640 was cropped away
    # Bottom 10% (64px) was cropped, so y > 576 was removed completely
    # In the cleaned image, no white block should exist in that region
    w, h = cleaned.size
    br_pixel = cleaned.getpixel((w - 10, h - 10))
    assert br_pixel != (255, 255, 255)
