"""Pollinations.ai free FLUX image provider implementation."""

from __future__ import annotations

import io
import logging
import os
import urllib.error
import urllib.parse
import urllib.request
from PIL import Image

from src.prompts import ScenePromptBuilder
from src.providers.base import ImageProvider
from src.providers.offline import OfflineImageProvider
from src.state import CharacterBible

logger = logging.getLogger("storybook.pollinations")


class PollinationsImageProvider(ImageProvider):
    """Generates diffusion illustrations using the free public endpoint on Pollinations.ai with unified style coherence fallback."""

    BASE_URL = "https://image.pollinations.ai/prompt"

    def __init__(
        self,
        model: str = "sana",
        width: int = 512,
        height: int = 512,
        timeout: int = 35,
    ):
        self.model = model
        self.width = width
        self.height = height
        self.fetch_width = width
        self.fetch_height = height
        self.timeout = timeout
        self.offline_fallback = OfflineImageProvider()
        self.fallback_engaged = False
        self.active_bible: CharacterBible | None = None
        self.active_char_sheet_path: str = ""

    def _fetch_image(self, prompt: str, seed: int) -> bytes:
        """Download generated image from Pollinations endpoint with automatic pacing and rate-limit backoff."""
        import time
        clean_prompt = " ".join(prompt.split()).strip()
        if len(clean_prompt) > 1000:
            clean_prompt = clean_prompt[:990].rsplit(" ", 1)[0]

        encoded_prompt = urllib.parse.quote(clean_prompt)
        url = (
            f"{self.BASE_URL}/{encoded_prompt}"
            f"?width={self.fetch_width}&height={self.fetch_height}&seed={seed}&model={self.model}"
            f"&nologo=true&enhance=false"
        )
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                )
            },
        )
        last_err = None
        for attempt in range(1, 6):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    data = resp.read()
                    time.sleep(10.0)  # Safe cooldown delay to prevent consecutive burst rate-limiting
                    return data
            except urllib.error.HTTPError as e:
                last_err = e
                # Rate limit / throttle error - back off with sufficient cooldown
                wait_sec = 14 + attempt * 4
                logger.warning(
                    "Pollinations HTTP %d attempt %d (rate-limit window active). Retrying in %ds...",
                    e.code,
                    attempt,
                    wait_sec,
                )
                time.sleep(wait_sec)
            except Exception as e:
                last_err = e
                logger.warning("Pollinations network connection error (%s).", e)
                time.sleep(5)

        raise RuntimeError(f"Pollinations request failed after 5 retries: {last_err}")

    @staticmethod
    def _strip_watermark(img: Image.Image, target_size: tuple[int, int] = (512, 512)) -> Image.Image:
        """
        Cleanly remove Pollinations bottom-right watermark.
        Crops off the bottom 10% of the image (where the watermark resides)
        and resizes cleanly to target square dimensions using high-quality Lanczos resampling.
        """
        w, h = img.size
        # Crop off bottom 10%
        crop_h = int(h * 0.90)
        crop_w = min(w, crop_h)
        cropped = img.crop((0, 0, crop_w, crop_w))
        return cropped.resize(target_size, Image.Resampling.LANCZOS)

    def switch_to_offline_all_pages(self, bible: CharacterBible, output_dir: str, seed: int = 42):
        """Switch ALL pages and character sheet to offline procedural illustrator for 100% consistency."""
        logger.warning("Switching ALL pages to offline procedural illustrator for 100%% consistency.")
        self.fallback_engaged = True
        sheet_path = os.path.join(output_dir, "character_sheet.png")
        self.offline_fallback.generate_character_sheet(bible, sheet_path, seed)
        for page_num in range(1, 6):
            page_path = os.path.join(output_dir, f"page_{page_num}.png")
            self.offline_fallback.generate_page_image(
                prompt=f"page {page_num}",
                char_sheet_path=sheet_path,
                output_path=page_path,
                seed=seed,
            )

    def generate_character_sheet(
        self,
        bible: CharacterBible,
        output_path: str,
        seed: int = 42,
    ) -> str:
        self.active_bible = bible
        self.active_char_sheet_path = output_path
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        if self.fallback_engaged:
            logger.info("Fallback already engaged; generating offline character model sheet.")
            return self.offline_fallback.generate_character_sheet(bible, output_path, seed)

        prompt = ScenePromptBuilder.build_character_sheet_prompt(bible)
        try:
            logger.info("Requesting Character Model Sheet from Pollinations (model=%s, seed=%d)...", self.model, seed)
            data = self._fetch_image(prompt, seed)
            img = Image.open(io.BytesIO(data)).convert("RGB")
            img = self._strip_watermark(img)
            img.save(output_path, "PNG")
            logger.info("Character Sheet saved from Pollinations: %s", output_path)
            return output_path
        except Exception as e:
            logger.warning(
                "Pollinations character sheet request failed (%s). "
                "Engaging unified offline fallback across character sheet and all pages.",
                e,
            )
            self.fallback_engaged = True
            return self.offline_fallback.generate_character_sheet(bible, output_path, seed)

    def generate_page_image(
        self,
        prompt: str,
        char_sheet_path: str,
        output_path: str,
        seed: int = 42,
        corrective_instructions: str = "",
    ) -> str:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        # If fallback is already engaged, strictly use offline to keep 100% art style coherence
        if self.fallback_engaged:
            if self.active_bible and char_sheet_path and os.path.exists(char_sheet_path):
                # Ensure the character sheet is also the matching offline procedural model sheet
                self.offline_fallback.generate_character_sheet(self.active_bible, char_sheet_path, seed)
            return self.offline_fallback.generate_page_image(
                prompt=prompt,
                char_sheet_path=char_sheet_path,
                output_path=output_path,
                seed=seed,
                corrective_instructions=corrective_instructions,
            )

        full_prompt = prompt
        if corrective_instructions:
            full_prompt += f" {corrective_instructions}"

        try:
            logger.info(
                "Requesting page illustration from Pollinations (model=%s, seed=%d, prompt_len=%d)...",
                self.model,
                seed,
                len(full_prompt),
            )
            data = self._fetch_image(full_prompt, seed)
            img = Image.open(io.BytesIO(data)).convert("RGB")
            img = self._strip_watermark(img)
            img.save(output_path, "PNG")
            logger.info("Page illustration saved from Pollinations: %s", output_path)
            return output_path
        except Exception as e:
            logger.warning(
                "Pollinations page image request failed (%s). Generating fallback for this page.",
                e,
            )
            return self.offline_fallback.generate_page_image(
                prompt=prompt,
                char_sheet_path=char_sheet_path,
                output_path=output_path,
                seed=seed,
                corrective_instructions=corrective_instructions,
            )
