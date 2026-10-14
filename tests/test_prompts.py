"""Unit tests for ScenePromptBuilder and verbatim character descriptor injection."""

from src.prompts import ScenePromptBuilder
from src.providers.offline import OfflineLLMProvider


def test_verbatim_character_descriptor_block_in_all_5_prompts():
    """
    CRITICAL EVALUATION TEST:
    Assert that the EXACT character descriptor block appears verbatim across all 5 page prompts.
    """
    llm = OfflineLLMProvider()
    parsed = llm.parse_prompt("A young, brave character discovering a hidden, magical garden")
    bible = llm.design_character(parsed)
    pages = llm.plan_story(parsed, bible)

    locked_descriptor = bible.descriptor_block
    assert len(locked_descriptor) > 50
    assert bible.wardrobe.signature_accessory in locked_descriptor

    prompts = []
    for page in pages:
        prompt = ScenePromptBuilder.build_page_prompt(bible=bible, page=page)
        prompts.append(prompt)

    # Check each prompt
    for i, p in enumerate(prompts, start=1):
        assert (
            locked_descriptor in p
        ), f"Verbatim character descriptor block missing in Page {i} prompt!"

    # Verify character sheet prompt includes locked descriptor
    sheet_prompt = ScenePromptBuilder.build_character_sheet_prompt(bible)
    assert locked_descriptor in sheet_prompt
