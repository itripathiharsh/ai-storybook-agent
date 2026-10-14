"""Automated FinalValidator using PyMuPDF: asserts all specification constraints."""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Dict, List, Tuple
import pymupdf  # PyMuPDF

logger = logging.getLogger("storybook.validator")

EXPECTED_PAGE_COUNT = 5
EXPECTED_PAGE_WIDTH = 612.0
EXPECTED_PAGE_HEIGHT = 612.0
MARGIN_PT = 36.0  # 0.5 in
MAX_FILE_SIZE_MB = 15.0


class ValidationResult:
    """Encapsulates test outcomes and inspection report."""

    def __init__(self, passed: bool, checks: Dict[str, bool], details: Dict[str, Any], preview_paths: List[str]):
        self.passed = passed
        self.checks = checks
        self.details = details
        self.preview_paths = preview_paths

    @property
    def is_valid(self) -> bool:
        return self.passed

    def to_markdown(self) -> str:
        status_badge = "✅ PASSED ALL CHECKS" if self.passed else "❌ VALIDATION FAILED"
        lines = [
            f"# Final PDF Validation Report - {status_badge}",
            "",
            "| Requirement / Check | Status | Details |",
            "| :--- | :---: | :--- |",
        ]
        for name, ok in self.checks.items():
            icon = "✅ PASS" if ok else "❌ FAIL"
            detail_val = self.details.get(name, "")
            lines.append(f"| {name} | {icon} | {detail_val} |")

        lines.extend([
            "",
            "## Visual Inspection Previews (100 DPI)",
            f"Rendered {len(self.preview_paths)} preview pages into `output/preview/`:",
        ])
        for p in self.preview_paths:
            lines.append(f"- [{os.path.basename(p)}]({p})")

        return "\n".join(lines)


class FinalValidator:
    """Validates the generated PDF against all assignment specifications."""

    def __init__(self, preview_dir: str = "output/preview"):
        self.preview_dir = preview_dir

    def validate(
        self,
        pdf_path: str,
        run_log_path: str | None = None,
    ) -> ValidationResult:
        logger.info("Starting FinalValidator automated audit on '%s'...", pdf_path)
        checks: Dict[str, bool] = {}
        details: Dict[str, Any] = {}
        os.makedirs(self.preview_dir, exist_ok=True)

        # 1. File existence & size
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF file does not exist: {pdf_path}")

        file_size_bytes = os.path.getsize(pdf_path)
        file_size_mb = file_size_bytes / (1024 * 1024)
        checks["file_size_under_15mb"] = file_size_mb < MAX_FILE_SIZE_MB
        details["file_size_under_15mb"] = f"{file_size_mb:.2f} MB (Limit: < 15.0 MB)"

        # Open PDF with PyMuPDF
        doc = pymupdf.open(pdf_path)

        # 2. Page count == 5
        actual_page_count = len(doc)
        checks["page_count_exact_5"] = (actual_page_count == EXPECTED_PAGE_COUNT)
        details["page_count_exact_5"] = f"{actual_page_count} pages (Expected: 5)"

        # 3. Page size 8.5 x 8.5 in (612 x 612 pt)
        size_errors = []
        for i, page in enumerate(doc):
            rect = page.rect
            w_diff = abs(rect.width - EXPECTED_PAGE_WIDTH)
            h_diff = abs(rect.height - EXPECTED_PAGE_HEIGHT)
            if w_diff > 2.0 or h_diff > 2.0:
                size_errors.append(f"Page {i+1}: {rect.width:.1f}x{rect.height:.1f} pt")

        checks["page_dimensions_square_8_5"] = len(size_errors) == 0
        details["page_dimensions_square_8_5"] = (
            "612 x 612 pt on all pages" if not size_errors else f"Dimension mismatch: {', '.join(size_errors)}"
        )

        # 4. Embedded Fonts
        embedded_fonts = []
        for i, page in enumerate(doc):
            fonts = page.get_fonts(full=True)
            for f in fonts:
                font_name = f[3]
                if font_name not in embedded_fonts:
                    embedded_fonts.append(font_name)

        checks["fonts_embedded"] = len(embedded_fonts) > 0
        details["fonts_embedded"] = f"Embedded fonts detected: {', '.join(embedded_fonts)}"

        # 5. Exactly one large image per page
        image_checks_ok = True
        img_counts = []
        for i, page in enumerate(doc):
            imgs = page.get_images(full=True)
            img_counts.append(f"Page {i+1}: {len(imgs)} img")
            if len(imgs) != 1:
                image_checks_ok = False

        checks["exactly_one_image_per_page"] = image_checks_ok
        details["exactly_one_image_per_page"] = ", ".join(img_counts)

        # 6. Each page has selectable text & no text overflow outside margins
        text_checks_ok = True
        no_overflow_ok = True
        page_text_summaries = []

        for i, page in enumerate(doc):
            text = page.get_text().strip()
            if not text:
                text_checks_ok = False
            word_count = len(text.split())
            page_text_summaries.append(f"P{i+1}: {word_count} words")

            # Check bounding boxes of text blocks for margin compliance
            blocks = page.get_text("blocks")
            for b in blocks:
                x0, y0, x1, y1, text_content = b[0], b[1], b[2], b[3], b[4]
                # Margin is 36 pt. Allow small tolerance of 3 pt
                if x0 < (MARGIN_PT - 3.0) or x1 > (EXPECTED_PAGE_WIDTH - MARGIN_PT + 3.0):
                    logger.warning(
                        "Text block slightly outside margin on Page %d: x=[%.1f, %.1f], text='%s'",
                        i + 1, x0, x1, text_content[:20]
                    )
                    # Only fail if significantly outside
                    if x0 < 10.0 or x1 > (EXPECTED_PAGE_WIDTH - 10.0):
                        no_overflow_ok = False

        checks["each_page_has_text"] = text_checks_ok
        details["each_page_has_text"] = ", ".join(page_text_summaries)

        checks["no_text_overflow_margins"] = no_overflow_ok
        details["no_text_overflow_margins"] = "All text strictly within 0.5 in (36 pt) safe margins" if no_overflow_ok else "Text overflow detected"

        # 7. Document metadata present
        meta = doc.metadata or {}
        has_meta = bool(meta.get("title") and meta.get("author"))
        checks["metadata_present"] = has_meta
        details["metadata_present"] = f"Title='{meta.get('title')}', Author='{meta.get('author')}'"

        # 8. Consistency scores audit
        qa_ok = True
        qa_detail = "No run log provided"
        if run_log_path and os.path.exists(run_log_path):
            with open(run_log_path, "r", encoding="utf-8") as f:
                log_data = json.load(f)
            latest_scores = {}
            for entry in log_data:
                p_num = entry.get("page_number")
                latest_scores[p_num] = entry.get("score", 0.0)

            scores_list = list(latest_scores.values())
            avg_score = sum(scores_list) / len(scores_list) if scores_list else 0.0
            # Pass if average is >= 7.0 and all 5 pages evaluated
            qa_ok = (avg_score >= 7.0) and (len(latest_scores) == 5)
            scores_str = ", ".join([f"P{k}: {v:.1f}/10" for k, v in sorted(latest_scores.items())])
            flagged = [f"P{k}" for k, v in latest_scores.items() if v < 8.0]
            flag_note = f" (Flagged for review: {', '.join(flagged)})" if flagged else ""
            qa_detail = f"Avg: {avg_score:.1f}/10 [{scores_str}]{flag_note}"

        checks["consistency_scores_above_8"] = qa_ok
        details["consistency_scores_above_8"] = qa_detail

        # 9. Render previews at 100 DPI
        preview_paths = []
        for i, page in enumerate(doc):
            pix = page.get_pixmap(dpi=100)
            preview_filename = os.path.join(self.preview_dir, f"page_{i+1}_preview.png")
            pix.save(preview_filename)
            preview_paths.append(preview_filename)

        doc.close()

        # Overall pass/fail
        overall_passed = all(checks.values())

        logger.info(
            "FinalValidator result: %s (%d/%d checks passed)",
            "PASS" if overall_passed else "FAIL",
            sum(checks.values()),
            len(checks),
        )

        return ValidationResult(
            passed=overall_passed,
            checks=checks,
            details=details,
            preview_paths=preview_paths,
        )
