"""StorybookPipeline orchestrator: ties all stages into a unified runnable flow."""

from __future__ import annotations

import json
import logging
import os
from typing import Callable, Optional
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from src.character import CharacterDesigner
from src.illustrator import Illustrator
from src.parser import PromptParser
from src.pdf_composer import PDFComposer
from src.providers.base import ImageProvider, LLMProvider
from src.providers.gemini import GeminiImageProvider, GeminiLLMProvider
from src.providers.offline import OfflineImageProvider, OfflineLLMProvider
from src.providers.pollinations import PollinationsImageProvider
from src.state import BookState
from src.story import StoryPlanner
from src.validator import FinalValidator, ValidationResult
from src.verifier import ConsistencyVerifier

logger = logging.getLogger("storybook.pipeline")
console = Console()


class StorybookPipeline:
    """Orchestrates the end-to-end children's book generation process."""

    def __init__(
        self,
        provider_mode: str = "auto",
        output_dir: str = "output",
        seed: int = 42,
        verify_enabled: bool = True,
        on_progress: Optional[Callable[[str, float], None]] = None,
    ):
        self.provider_mode = provider_mode.lower()
        self.output_dir = output_dir
        self.seed = seed
        self.verify_enabled = verify_enabled
        self.on_progress = on_progress
        self.llm_provider, self.image_provider = self._resolve_providers()

    def _resolve_providers(self) -> tuple[LLMProvider, ImageProvider]:
        has_key = bool(os.getenv("GEMINI_API_KEY"))
        llm = GeminiLLMProvider() if has_key else OfflineLLMProvider()
        if self.provider_mode == "offline":
            logger.info("Using Offline procedural illustrator as requested.")
            return llm, OfflineImageProvider()
        logger.info("Using Pollinations AI as the dedicated image provider.")
        return llm, PollinationsImageProvider()

    def _notify_progress(self, stage_name: str, pct: float):
        if self.on_progress:
            self.on_progress(stage_name, pct)

    def run(self, prompt: str) -> tuple[BookState, ValidationResult]:
        os.makedirs(self.output_dir, exist_ok=True)
        run_log_path = os.path.join(self.output_dir, "run_log.json")

        state = BookState(
            prompt=prompt,
            output_dir=self.output_dir,
            seed=self.seed,
            provider_used=self.provider_mode,
        )

        console.print(Panel(f"[bold cyan]Story Prompt:[/bold cyan] {prompt}", title="Starting Storybook Pipeline"))

        # Stage 1: Prompt Parsing
        self._notify_progress("Parsing Prompt", 0.10)
        parser = PromptParser(self.llm_provider)
        parsed = parser.parse(prompt)
        state.parsed_prompt = parsed

        # Stage 2: Character Designer
        self._notify_progress("Designing Character Bible", 0.25)
        designer = CharacterDesigner(self.llm_provider)
        bible = designer.design(parsed)
        state.character_bible = bible

        bible_path = os.path.join(self.output_dir, "character_bible.json")
        with open(bible_path, "w", encoding="utf-8") as f:
            f.write(bible.model_dump_json(indent=2))

        # Stage 3: Story Planning
        self._notify_progress("Planning 5-Page Story Outline", 0.40)
        planner = StoryPlanner(self.llm_provider)
        pages = planner.plan(parsed, bible)
        state.pages = pages

        outline_path = os.path.join(self.output_dir, "story_outline.json")
        with open(outline_path, "w", encoding="utf-8") as f:
            json.dump([p.model_dump() for p in pages], f, indent=2)

        # Stage 4: Illustrating Character Sheet
        self._notify_progress("Generating Character Reference Sheet", 0.55)
        verifier = ConsistencyVerifier(self.llm_provider, log_path=run_log_path)
        illustrator = Illustrator(
            provider=self.image_provider,
            verifier=verifier,
            output_dir=self.output_dir,
            seed=self.seed,
            verify_enabled=self.verify_enabled,
        )
        sheet_path = illustrator.generate_character_sheet(bible)
        state.character_sheet_path = sheet_path

        # Stage 5: Illustrating Page Images with Consistency Loop
        self._notify_progress("Illustrating Story Pages with QA Verifier", 0.70)
        state.pages = illustrator.illustrate_all_pages(
            bible=bible,
            pages=state.pages,
            char_sheet_path=sheet_path,
        )
        state.run_log = verifier.get_log_summary()

        # Stage 6: PDF Composition
        self._notify_progress("Composing 8.5x8.5 in Picture Book PDF", 0.85)
        pdf_slug = parsed.slug or "storybook"
        pdf_filename = f"{pdf_slug}.pdf"
        pdf_path = os.path.join(self.output_dir, pdf_filename)

        # Derive dynamic book title
        if "magical garden" in parsed.raw_prompt.lower() or (state.character_bible and state.character_bible.name.lower() == "leo"):
            book_title = "The Secret of the Magical Garden"
        elif state.character_bible and state.character_bible.name:
            book_title = f"{state.character_bible.name}'s Big Adventure"
        else:
            book_title = "My Storybook Adventure"

        composer = PDFComposer()
        composer.compose_book(
            state=state,
            output_pdf_path=pdf_path,
            book_title=book_title,
        )
        state.pdf_path = pdf_path

        # Stage 7: Automated Final Validation
        self._notify_progress("Running Final Automated PyMuPDF Validation", 0.95)
        preview_dir = os.path.join(self.output_dir, "preview")
        validator = FinalValidator(preview_dir=preview_dir)
        val_result = validator.validate(pdf_path, run_log_path=run_log_path)

        # Save validation report
        val_report_path = os.path.join(self.output_dir, "validation_report.md")
        with open(val_report_path, "w", encoding="utf-8") as f:
            f.write(val_result.to_markdown())

        self._notify_progress("Complete", 1.0)

        # Print Rich Summary Table
        self._print_summary(state, val_result)

        return state, val_result

    def _print_summary(self, state: BookState, val_result: ValidationResult):
        table = Table(title="Pipeline Execution Summary", show_header=True, header_style="bold magenta")
        table.add_column("Pipeline Stage / Asset", style="cyan")
        table.add_column("Status / Path", style="green")

        table.add_row("Protagonist Name", state.character_bible.name if state.character_bible else "N/A")
        table.add_row("Signature Accessory", state.character_bible.wardrobe.signature_accessory if state.character_bible else "N/A")
        table.add_row("Character Sheet", state.character_sheet_path or "N/A")
        table.add_row("Illustrated Pages", f"{len(state.pages)} pages generated")
        table.add_row("PDF Output", state.pdf_path or "N/A")
        val_status = "[bold green]PASS[/bold green]" if val_result.passed else "[bold red]FAIL[/bold red]"
        table.add_row("PyMuPDF Validation", val_status)

        console.print(table)
