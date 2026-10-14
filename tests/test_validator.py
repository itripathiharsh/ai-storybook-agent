"""Unit tests for FinalValidator checks and report generation."""

import os
from src.pdf_composer import PDFComposer
from src.providers.offline import OfflineImageProvider, OfflineLLMProvider
from src.state import BookState
from src.validator import FinalValidator


def test_final_validator_pass(tmp_path):
    """Test that FinalValidator successfully passes on compliant PDF."""
    out_dir = str(tmp_path / "val_test")
    os.makedirs(out_dir, exist_ok=True)

    llm = OfflineLLMProvider()
    img_prov = OfflineImageProvider(width=600, height=600)

    parsed = llm.parse_prompt("A brave girl discovering a garden")
    bible = llm.design_character(parsed)
    pages = llm.plan_story(parsed, bible)

    for page in pages:
        img_path = os.path.join(out_dir, f"page_{page.page_number}.png")
        img_prov.generate_page_image(f"page {page.page_number}", "sheet", img_path)
        page.image_path = img_path

    state = BookState(
        prompt="A brave girl discovering a garden",
        parsed_prompt=parsed,
        character_bible=bible,
        pages=pages,
        output_dir=out_dir,
    )

    pdf_out = os.path.join(out_dir, "compliant.pdf")
    composer = PDFComposer()
    composer.compose_book(state, pdf_out, book_title="Compliant Book")

    preview_dir = os.path.join(out_dir, "preview")
    validator = FinalValidator(preview_dir=preview_dir)
    result = validator.validate(pdf_out)

    assert result.checks["page_count_exact_5"] is True
    assert result.checks["page_dimensions_square_8_5"] is True
    assert result.checks["exactly_one_image_per_page"] is True
    assert result.checks["each_page_has_text"] is True
    assert result.checks["no_text_overflow_margins"] is True
    assert result.checks["file_size_under_15mb"] is True
    assert result.checks["metadata_present"] is True
    assert len(result.preview_paths) == 5
