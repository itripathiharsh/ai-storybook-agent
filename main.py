"""Main CLI entrypoint for the AI Storybook Agent."""

from __future__ import annotations

import argparse
import logging
import sys
from rich.logging import RichHandler

from src.pipeline import StorybookPipeline

# Configure rich logging
logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    datefmt="[%X]",
    handlers=[RichHandler(rich_tracebacks=True, show_path=False)],
)
logger = logging.getLogger("storybook.cli")

DEFAULT_TEST_PROMPT = (
    "Create a five-page children's book story outline about a young, brave character "
    "discovering a hidden, magical garden, ensuring the main character remains graphically "
    "consistent across all pages, and format the final result as a clean, downloadable PDF."
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Autonomous AI Agent: Single prompt to illustrated 5-page children's book PDF with character consistency.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--prompt",
        type=str,
        default=DEFAULT_TEST_PROMPT,
        help="Story prompt for the children's book.",
    )
    parser.add_argument(
        "--provider",
        type=str,
        default="pollinations",
        help="Image provider to use (dedicated: 'pollinations').",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Deterministic generation seed.",
    )
    parser.add_argument(
        "--out",
        type=str,
        default="output",
        help="Output directory for generated PDF and assets.",
    )
    parser.add_argument(
        "--no-verify",
        action="store_true",
        help="Bypass the consistency verifier QA loop.",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    pipeline = StorybookPipeline(
        provider_mode=args.provider,
        output_dir=args.out,
        seed=args.seed,
        verify_enabled=not args.no_verify,
    )

    try:
        state, val_result = pipeline.run(args.prompt)
        if not val_result.passed:
            logger.error("Final validation failed on some assertions. Check output/validation_report.md")
            sys.exit(1)

        logger.info("[SUCCESS] Storybook successfully generated at: %s", state.pdf_path)
    except Exception as e:
        logger.exception("Pipeline failed with error: %s", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
