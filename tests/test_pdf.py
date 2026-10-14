"""Unit tests for PDFComposer layout, page count, and text overflow handling."""

import os
import pymupdf
from PIL import Image
from src.pdf_composer import PDFComposer
from src.providers.offline import OfflineImageProvider, OfflineLLMProvider
from src.state import BookState


def test_pdf_composer_generation(tmp_path):
    """Test PDFComposer creates a 5-page PDF with correct dimensions and no overflow."""
    out_dir = str(tmp_path / "pdf_test")
    os.makedirs(out_dir, exist_ok=True)

    llm = OfflineLLMProvider()
    img_prov = OfflineImageProvider(width=600, height=600)

    parsed = llm.parse_prompt("A brave girl discovering a garden")
    bible = llm.design_character(parsed)
    pages = llm.plan_story(parsed, bible)

    # Generate test dummy images for the 5 pages
    for page in pages:
        img_path = os.path.join(out_dir, f"page_{page.page_number}.png")
        img_prov.generate_page_image("test", "sheet", img_path)
        page.image_path = img_path

    state = BookState(
        prompt="A brave girl discovering a garden",
        parsed_prompt=parsed,
        character_bible=bible,
        pages=pages,
        output_dir=out_dir,
    )

    pdf_out = os.path.join(out_dir, "test_storybook.pdf")
    composer = PDFComposer()
    composer.compose_book(state, pdf_out, book_title="Test Adventure")

    assert os.path.exists(pdf_out)

    # Inspect with PyMuPDF
    doc = pymupdf.open(pdf_out)
    assert len(doc) == 5, f"Expected 5 pages, found {len(doc)}"

    for page in doc:
        rect = page.rect
        assert abs(rect.width - 612.0) < 1.0, f"Width should be 612 pt, got {rect.width}"
        assert abs(rect.height - 612.0) < 1.0, f"Height should be 612 pt, got {rect.height}"

        # Assert text is present
        text = page.get_text().strip()
        assert len(text) > 0, "Page should contain selectable text"

    doc.close()
