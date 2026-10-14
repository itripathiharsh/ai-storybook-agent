"""ReportLab PDFComposer: produces authentic publication-grade children's picture books."""

from __future__ import annotations

import datetime
import logging
import os
from typing import List, Optional, Tuple
from PIL import Image, ImageDraw, ImageOps
from reportlab.lib.colors import HexColor
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from src.state import BookState, PageBeat

logger = logging.getLogger("storybook.pdf")

# Standard children's picture-book dimensions
PAGE_WIDTH = 8.5 * inch    # 612.0 points
PAGE_HEIGHT = 8.5 * inch   # 612.0 points
MARGIN = 0.5 * inch        # 36.0 points

# Storybook Color Tokens
COLOR_PAGE_BG = HexColor("#FDFBF7")        # Warm storybook parchment
COLOR_FRAME_OUTER = HexColor("#E5DAC6")    # Delicate warm outer frame
COLOR_FRAME_INNER = HexColor("#F0E8D9")    # Soft secondary frame
COLOR_TEXT_BODY = HexColor("#2D241E")      # Deep charcoal-brown (contrast > 14:1)
COLOR_TEXT_ACCENT = HexColor("#8C4E2D")    # Terracotta warm storybook accent
COLOR_TEXT_PAGE_NUM = HexColor("#998776")  # Muted warm taupe for folio
COLOR_HEADER_TITLE = HexColor("#422817")   # Deep chocolate title brown


class PDFComposer:
    """Builds an authentic 5-page children's storybook PDF with publication-grade aesthetics."""

    def __init__(self, fonts_dir: str = "assets/fonts"):
        self.fonts_dir = fonts_dir
        self.regular_font_name = "Helvetica"
        self.bold_font_name = "Helvetica-Bold"
        self._register_fonts()

    def _register_fonts(self):
        """Register matched TrueType font families (Regular + Bold from same family)."""
        candidate_families = [
            ("ComicNeue", "ComicNeue-Regular.ttf", "ComicNeue-Bold.ttf"),
            ("Sniglet", "Sniglet-Regular.ttf", "Sniglet-ExtraBold.ttf"),
            ("Nunito", "Nunito-Regular.ttf", "Nunito-Bold.ttf"),
        ]

        # First, try to register a matched family where both regular and bold exist
        for family_name, reg_file, bold_file in candidate_families:
            reg_path = os.path.join(self.fonts_dir, reg_file)
            bold_path = os.path.join(self.fonts_dir, bold_file)
            if os.path.exists(reg_path) and os.path.exists(bold_path):
                try:
                    reg_id = f"{family_name}-Regular"
                    bold_id = f"{family_name}-Bold"
                    pdfmetrics.registerFont(TTFont(reg_id, reg_path))
                    pdfmetrics.registerFont(TTFont(bold_id, bold_path))
                    self.regular_font_name = reg_id
                    self.bold_font_name = bold_id
                    logger.info("Registered matched font family: %s (%s, %s)", family_name, reg_id, bold_id)
                    return
                except Exception as e:
                    logger.warning("Could not register font family %s: %s", family_name, e)

        # Fallback to individually registering available fonts
        singles_regular = [
            ("Nunito-Regular", "Nunito-Regular.ttf"),
            ("ComicNeue-Regular", "ComicNeue-Regular.ttf"),
            ("Sniglet-Regular", "Sniglet-Regular.ttf"),
        ]
        singles_bold = [
            ("ComicNeue-Bold", "ComicNeue-Bold.ttf"),
            ("Sniglet-ExtraBold", "Sniglet-ExtraBold.ttf"),
            ("Nunito-Bold", "Nunito-Bold.ttf"),
        ]
        for font_id, filename in singles_regular:
            path = os.path.join(self.fonts_dir, filename)
            if os.path.exists(path):
                try:
                    pdfmetrics.registerFont(TTFont(font_id, path))
                    self.regular_font_name = font_id
                    break
                except Exception:
                    pass

        for font_id, filename in singles_bold:
            path = os.path.join(self.fonts_dir, filename)
            if os.path.exists(path):
                try:
                    pdfmetrics.registerFont(TTFont(font_id, path))
                    self.bold_font_name = font_id
                    break
                except Exception:
                    pass

    def _prepare_rounded_image(
        self,
        source_path: str,
        target_path: str,
        corner_radius: int = 24,
    ) -> str:
        """
        Processes illustration image: applies smooth rounded corners and a soft warm storybook border.
        Blends seamlessly onto the parchment page background.
        """
        img = Image.open(source_path).convert("RGBA")
        w, h = img.size

        # Guarantee square aspect ratio and eliminate bottom margin
        if w != h:
            min_dim = min(w, h)
            img = img.crop((0, 0, min_dim, min_dim))
            w = h = min_dim

        # Create smooth rounded anti-aliased mask at 2x resolution
        mask = Image.new("L", (w * 2, h * 2), 0)
        draw = ImageDraw.Draw(mask)
        draw.rounded_rectangle(
            [0, 0, w * 2, h * 2],
            radius=corner_radius * 2,
            fill=255,
        )
        mask = mask.resize((w, h), Image.Resampling.LANCZOS)

        # Composite onto warm parchment background (#FDFBF7)
        background = Image.new("RGBA", (w, h), (253, 251, 247, 255))
        rounded_img = Image.composite(img, background, mask)

        # Draw soft subtle outer storybook border
        border_draw = ImageDraw.Draw(rounded_img)
        border_draw.rounded_rectangle(
            [1, 1, w - 2, h - 2],
            radius=corner_radius,
            outline=(218, 206, 188, 220),
            width=4,
        )

        os.makedirs(os.path.dirname(os.path.abspath(target_path)), exist_ok=True)
        final_img = rounded_img.convert("RGB")
        final_img.save(target_path, "JPEG", quality=95, dpi=(300, 300))
        return target_path

    def _wrap_text_lines(
        self,
        text: str,
        font_name: str,
        font_size: float,
        max_width: float,
    ) -> List[str]:
        """
        Wrap text into lines fitting within max_width using balanced text wrapping.
        Eliminates orphan single-word line breaks and creates visually harmonious paragraphs.
        """
        words = text.split()
        if not words:
            return []

        # 1. Initial greedy wrap
        greedy_lines: List[List[str]] = []
        curr: List[str] = []
        for word in words:
            test_line = " ".join(curr + [word])
            line_width = pdfmetrics.stringWidth(test_line, font_name, font_size)
            if line_width <= max_width:
                curr.append(word)
            else:
                if curr:
                    greedy_lines.append(curr)
                    curr = [word]
                else:
                    greedy_lines.append([word])
                    curr = []
        if curr:
            greedy_lines.append(curr)

        if len(greedy_lines) <= 1:
            return [" ".join(line) for line in greedy_lines]

        # 2. Balanced re-wrapping to prevent orphan trailing line (avoid orphan words)
        lines = [list(line) for line in greedy_lines]
        for _ in range(3):
            # If the last line has fewer than 3 words and the previous line has at least 4 words
            if len(lines[-1]) < 3 and len(lines) >= 2 and len(lines[-2]) >= 4:
                word_to_shift = lines[-2][-1]
                test_prev = " ".join(lines[-2][:-1])
                test_last = " ".join([word_to_shift] + lines[-1])
                if pdfmetrics.stringWidth(test_last, font_name, font_size) <= max_width:
                    lines[-2].pop()
                    lines[-1].insert(0, word_to_shift)
                else:
                    break
            else:
                break

        return [" ".join(line) for line in lines if line]

    def _render_story_text(
        self,
        c: canvas.Canvas,
        text: str,
        x: float,
        start_y: float,
        max_width: float,
        max_height: float,
        initial_font_size: float = 14.5,
        min_font_size: float = 13.0,
    ):
        """
        Renders narrative text with an elegant storybook opening word and balanced typographic flow.
        Eliminates awkward letter splits and orphan word lines.
        """
        clean_text = " ".join(text.split()).strip()
        if not clean_text:
            return

        font_size = initial_font_size
        line_spacing_mult = 1.50
        leading = font_size * line_spacing_mult

        lines = self._wrap_text_lines(clean_text, self.regular_font_name, font_size, max_width)
        total_h = len(lines) * leading

        while total_h > max_height and font_size > min_font_size:
            font_size -= 0.5
            leading = font_size * line_spacing_mult
            lines = self._wrap_text_lines(clean_text, self.regular_font_name, font_size, max_width)
            total_h = len(lines) * leading

        leading = font_size * line_spacing_mult

        if not lines:
            return

        # First line: format the first word as an elegant bold storybook lead-in
        first_line_words = lines[0].split()
        first_word = first_line_words[0]
        rest_of_first_line = " ".join(first_line_words[1:])

        curr_y = start_y

        # Draw opening word in bold accent color
        c.saveState()
        c.setFont(self.bold_font_name, font_size + 0.5)
        c.setFillColor(COLOR_TEXT_ACCENT)
        c.drawString(x, curr_y, first_word)
        first_w_advance = pdfmetrics.stringWidth(first_word + " ", self.bold_font_name, font_size + 0.5)
        c.restoreState()

        # Draw the remainder of line 1
        c.saveState()
        c.setFont(self.regular_font_name, font_size)
        c.setFillColor(COLOR_TEXT_BODY)
        if rest_of_first_line:
            c.drawString(x + first_w_advance, curr_y, rest_of_first_line)
        curr_y -= leading

        # Draw subsequent lines with clean left alignment
        for line in lines[1:]:
            c.drawString(x, curr_y, line)
            curr_y -= leading

        c.restoreState()

    def _draw_storybook_page_decorations(self, c: canvas.Canvas, page_num: int):
        """Draws warm parchment page background and delicate vector bookbinding frames."""
        c.saveState()

        # 1. Full page parchment background
        c.setFillColor(COLOR_PAGE_BG)
        c.rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, fill=1, stroke=0)

        # 2. Outer decorative frame inset 16 pt
        frame_inset = 16.0
        frame_w = PAGE_WIDTH - 2 * frame_inset
        frame_h = PAGE_HEIGHT - 2 * frame_inset
        c.setStrokeColor(COLOR_FRAME_OUTER)
        c.setLineWidth(1.2)
        c.rect(frame_inset, frame_inset, frame_w, frame_h, fill=0, stroke=1)

        # 3. Inner fine hairline border inset 20 pt
        inner_inset = 20.0
        inner_w = PAGE_WIDTH - 2 * inner_inset
        inner_h = PAGE_HEIGHT - 2 * inner_inset
        c.setStrokeColor(COLOR_FRAME_INNER)
        c.setLineWidth(0.6)
        c.rect(inner_inset, inner_inset, inner_w, inner_h, fill=0, stroke=1)

        # 4. Corner ornamental accents
        accent_len = 8.0
        c.setStrokeColor(HexColor("#C9B8A0"))
        c.setLineWidth(1.0)
        # Top-left
        c.line(frame_inset + 4, frame_inset + frame_h - 4, frame_inset + 4 + accent_len, frame_inset + frame_h - 4)
        c.line(frame_inset + 4, frame_inset + frame_h - 4, frame_inset + 4, frame_inset + frame_h - 4 - accent_len)
        # Top-right
        c.line(frame_inset + frame_w - 4, frame_inset + frame_h - 4, frame_inset + frame_w - 4 - accent_len, frame_inset + frame_h - 4)
        c.line(frame_inset + frame_w - 4, frame_inset + frame_h - 4, frame_inset + frame_w - 4, frame_inset + frame_h - 4 - accent_len)
        # Bottom-left
        c.line(frame_inset + 4, frame_inset + 4, frame_inset + 4 + accent_len, frame_inset + 4)
        c.line(frame_inset + 4, frame_inset + 4, frame_inset + 4, frame_inset + 4 + accent_len)
        # Bottom-right
        c.line(frame_inset + frame_w - 4, frame_inset + 4, frame_inset + frame_w - 4 - accent_len, frame_inset + 4)
        c.line(frame_inset + frame_w - 4, frame_inset + 4, frame_inset + frame_w - 4, frame_inset + 4 + accent_len)

        c.restoreState()

    def compose_book(
        self,
        state: BookState,
        output_pdf_path: str,
        book_title: str = "The Secret of the Magical Garden",
    ) -> str:
        """Composes a high-aesthetic 5-page children's storybook PDF."""
        os.makedirs(os.path.dirname(os.path.abspath(output_pdf_path)), exist_ok=True)
        logger.info("Composing storybook PDF to '%s'...", output_pdf_path)

        c = canvas.Canvas(output_pdf_path, pagesize=(PAGE_WIDTH, PAGE_HEIGHT))

        # Set document metadata
        c.setTitle(book_title)
        c.setAuthor("AI Storybook Agent")
        c.setSubject("Children's Picture Book")
        c.setCreator("AI Storybook Agent - Autonomous Pipeline")

        pages = state.pages
        total_pages = 5
        cache_dir = os.path.join(state.output_dir, "cache")
        os.makedirs(cache_dir, exist_ok=True)

        # EXACT, IDENTICAL SQUARE IMAGE POSITION & DIMENSIONS ON ALL 5 PAGES (Requirement 5)
        IMG_SIZE = 400.0  # Enlarged square image frame
        img_x = (PAGE_WIDTH - IMG_SIZE) / 2.0  # Centered horizontally: 106.0 pt
        img_y = 160.0  # Identical vertical baseline across ALL pages
        img_w = IMG_SIZE
        img_h = IMG_SIZE

        # Text panel directly aligned with the square illustration width
        text_x = img_x
        text_w = img_w
        text_start_y = img_y - 20.0  # Starts at y = 140.0 pt
        text_usable_h = text_start_y - (MARGIN + 12.0)

        for i in range(total_pages):
            page_num = i + 1
            page_data = pages[i] if i < len(pages) else None
            if not page_data:
                raise ValueError(f"Missing page beat data for page {page_num}")

            is_page_1 = (page_num == 1)

            # -------------------------------------------------------------
            # 1. Warm Storybook Background & Framing
            # -------------------------------------------------------------
            self._draw_storybook_page_decorations(c, page_num)

            # -------------------------------------------------------------
            # 2. Page 1 Header: Story Title Banner (Centered in Top Margin)
            # -------------------------------------------------------------
            if is_page_1:
                header_y = 574.0
                c.saveState()
                c.setFont(self.bold_font_name, 14.0)
                c.setFillColor(COLOR_HEADER_TITLE)
                title_str = f"~  {book_title.upper()}  ~"
                title_w = pdfmetrics.stringWidth(title_str, self.bold_font_name, 14.0)
                c.drawString((PAGE_WIDTH - title_w) / 2.0, header_y, title_str)
                c.restoreState()

            # -------------------------------------------------------------
            # 3. Illustration Container: Exactly Identical Square Frame on ALL 5 Pages
            # -------------------------------------------------------------
            raw_img_path = page_data.image_path or os.path.join(state.output_dir, f"page_{page_num}.png")
            if not os.path.exists(raw_img_path):
                raise FileNotFoundError(f"Illustration image not found: {raw_img_path}")

            # Pre-process image with rounded corners
            rounded_path = os.path.join(cache_dir, f"rounded_page_{page_num}.jpg")
            self._prepare_rounded_image(raw_img_path, rounded_path, corner_radius=18)

            # Draw exactly one illustration per page (identical size, square, centered)
            c.drawImage(
                rounded_path,
                img_x,
                img_y,
                width=img_w,
                height=img_h,
                preserveAspectRatio=True,
                anchor="c",
            )

            # -------------------------------------------------------------
            # 4. Story Narrative Text (Balanced Typography, Reduced Dead Space)
            # -------------------------------------------------------------
            self._render_story_text(
                c=c,
                text=page_data.story_text,
                x=text_x,
                start_y=text_start_y,
                max_width=text_w,
                max_height=text_usable_h,
                initial_font_size=14.5,
                min_font_size=13.0,
            )

            # -------------------------------------------------------------
            # 5. Storybook Folio Footer ("~ 1 ~")
            # -------------------------------------------------------------
            c.saveState()
            c.setFont(self.regular_font_name, 10.0)
            c.setFillColor(COLOR_TEXT_PAGE_NUM)
            footer_str = f"~  {page_num}  ~"
            footer_w = pdfmetrics.stringWidth(footer_str, self.regular_font_name, 10.0)
            c.drawString((PAGE_WIDTH - footer_w) / 2.0, MARGIN - 12.0, footer_str)
            c.restoreState()

            # Finish Page
            c.showPage()

        c.save()
        logger.info("Storybook PDF composition complete: %s (5 pages)", output_pdf_path)
        return output_pdf_path
