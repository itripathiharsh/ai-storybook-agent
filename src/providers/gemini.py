"""Google Gemini LLM and Image provider implementations using the google-genai SDK."""

from __future__ import annotations

import json
import logging
import os
import re
from typing import List, Tuple
from dotenv import load_dotenv
from slugify import slugify

from src.providers.base import ImageProvider, LLMProvider
from src.state import CharacterBible, PageBeat, ParsedPrompt

logger = logging.getLogger("storybook.gemini")
load_dotenv()


class GeminiLLMProvider(LLMProvider):
    """Google Gemini provider for prompt parsing, character design, story planning, and vision QA."""

    FALLBACK_TEXT_MODELS = [
        "gemini-2.5-flash-lite",
        "gemini-flash-latest",
    ]

    def __init__(self, api_key: str | None = None, model_name: str | None = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "GEMINI_API_KEY is not set. Please add it to your .env file or pass it to GeminiLLMProvider."
            )
        self.text_model = model_name or os.getenv("GEMINI_TEXT_MODEL", "gemini-2.5-flash")
        self.vision_model = os.getenv("GEMINI_VISION_MODEL", "gemini-2.5-flash")

    def _call_content(self, contents, response_mime_type: str = "application/json", temperature: float = 0.5) -> str:
        """Invoke generateContent via high-speed, direct HTTP REST without SDK SSL hang."""
        import urllib.request
        import json

        models_to_try = [self.text_model, "gemini-2.5-flash-lite", "gemini-2.5-flash"]

        if isinstance(contents, str):
            text_prompt = contents
        elif isinstance(contents, list):
            text_prompt = "\n\n".join(str(c) for c in contents)
        else:
            text_prompt = str(contents)

        payload = {
            "contents": [{"parts": [{"text": text_prompt}]}],
            "generationConfig": {
                "temperature": temperature,
            }
        }
        if response_mime_type:
            payload["generationConfig"]["responseMimeType"] = response_mime_type

        body = json.dumps(payload).encode("utf-8")
        last_error = None

        for m in models_to_try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={self.api_key}"
            req = urllib.request.Request(
                url,
                data=body,
                headers={"Content-Type": "application/json", "User-Agent": "StorybookStudio/2.0"},
            )
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    res_data = json.loads(resp.read().decode("utf-8"))
                    text = res_data["candidates"][0]["content"]["parts"][0]["text"]
                    if text:
                        return text
            except Exception as e:
                last_error = e
                logger.warning("Gemini REST model '%s' failed (%s). Trying candidate...", m, e)
                continue

        raise RuntimeError(f"All Gemini REST models failed: {last_error}")

    def parse_prompt(self, prompt: str) -> ParsedPrompt:
        sys_prompt = (
            "You are an expert children's literature editor. Analyze the user prompt and return a JSON object with: "
            "'theme' (string reflecting core emotional/narrative theme), "
            "'protagonist_type' (string describing the requested protagonist or hero), "
            "'setting' (string describing the primary setting/world suited to the story), "
            "'tone' (string), "
            "'target_age' ('4-7'), "
            "'slug' (a clean hyphenated URL-friendly slug, e.g. 'superman-flying-puppy-rescue'). "
            "Return valid JSON ONLY."
        )
        try:
            text = self._call_content(
                contents=[sys_prompt, f"User Prompt: {prompt}"],
                response_mime_type="application/json",
                temperature=0.4,
            )
            data = json.loads(text)
            return ParsedPrompt(
                raw_prompt=prompt,
                theme=data.get("theme", "adventure, kindness, and bravery"),
                protagonist_type=data.get("protagonist_type", "young heroic child"),
                setting=data.get("setting", "a vibrant neighborhood and open sky"),
                tone=data.get("tone", "gentle, exciting, warm"),
                target_age="4-7",
                slug=data.get("slug", slugify(prompt[:40])),
            )
        except Exception as e:
            logger.warning("Gemini parse_prompt failed (%s). Falling back to offline parser.", e)
            from src.providers.offline import OfflineLLMProvider
            return OfflineLLMProvider().parse_prompt(prompt)

    def design_character(self, parsed: ParsedPrompt) -> CharacterBible:
        schema_desc = (
            "Design a complete Character Bible for a children's picture book protagonist tailored to the user's story.\n"
            f"User Prompt: '{parsed.raw_prompt}'\n"
            f"Protagonist Type: '{parsed.protagonist_type}'\n"
            f"Setting: '{parsed.setting}'\n"
            f"Theme: '{parsed.theme}'\n\n"
            "Return a JSON object strictly matching this schema:\n"
            "{\n"
            '  "name": "string",\n'
            '  "age": 6,\n'
            '  "species_or_type": "string",\n'
            '  "face": {\n'
            '    "skin_tone_hex": "#F5D0A9",\n'
            '    "eye_shape_and_color_hex": "large round brown eyes #5D4037",\n'
            '    "hair_style_length_color_hex": "short tousled dark hair #222222",\n'
            '    "distinguishing_marks": "string"\n'
            "  },\n"
            '  "body": {\n'
            '    "height_impression": "string",\n'
            '    "build": "string"\n'
            "  },\n"
            '  "wardrobe": {\n'
            '    "top_garment": "bright blue hero tunic with crest #1E88E5",\n'
            '    "bottom_garment": "blue trousers #1565C0",\n'
            '    "footwear": "red hero boots #E53935",\n'
            '    "signature_accessory": "a flowing bright red hero cape #D32F2F"\n'
            "  },\n"
            '  "personality_traits": ["curious", "brave", "kind"],\n'
            '  "signature_pose_and_expression": "string",\n'
            '  "art_style_lock": "soft watercolor children\'s book illustration, rounded shapes, warm palette, thick gentle outlines",\n'
            '  "negative_constraints": ["no photorealism", "signature accessory must never be omitted", "no text in image"]\n'
            "}\n"
            "CRITICAL: ALL colors must contain explicit hex codes (e.g. #D32F2F). The signature accessory must be iconic, portable, and suited to the character."
        )

        try:
            text = self._call_content(
                contents=[schema_desc],
                response_mime_type="application/json",
                temperature=0.5,
            )
            data = json.loads(text)
            # Ensure exactly 3 personality traits
            traits = data.get("personality_traits", [])
            if len(traits) > 3:
                data["personality_traits"] = traits[:3]
            elif len(traits) < 3:
                data["personality_traits"] = (traits + ["curious", "brave", "kind"])[:3]

            # Sanitize hex colors if missing
            if "face" in data and isinstance(data["face"], dict):
                if "#" not in data["face"].get("skin_tone_hex", ""):
                    data["face"]["skin_tone_hex"] = f"{data['face'].get('skin_tone_hex', 'peach')} #F5D0A9"
                if "#" not in data["face"].get("eye_shape_and_color_hex", ""):
                    data["face"]["eye_shape_and_color_hex"] = f"{data['face'].get('eye_shape_and_color_hex', 'hazel eyes')} #5D4037"
                if "#" not in data["face"].get("hair_style_length_color_hex", ""):
                    data["face"]["hair_style_length_color_hex"] = f"{data['face'].get('hair_style_length_color_hex', 'chestnut curls')} #3E2723"

            if "wardrobe" in data and isinstance(data["wardrobe"], dict):
                if "#" not in data["wardrobe"].get("top_garment", ""):
                    data["wardrobe"]["top_garment"] = f"{data['wardrobe'].get('top_garment', 'knit sweater')} #4A7C59"
                if "#" not in data["wardrobe"].get("bottom_garment", ""):
                    data["wardrobe"]["bottom_garment"] = f"{data['wardrobe'].get('bottom_garment', 'denim overalls')} #2C4D75"
                if "#" not in data["wardrobe"].get("footwear", ""):
                    data["wardrobe"]["footwear"] = f"{data['wardrobe'].get('footwear', 'yellow boots')} #E5A93C"
                if "#" not in data["wardrobe"].get("signature_accessory", ""):
                    data["wardrobe"]["signature_accessory"] = f"{data['wardrobe'].get('signature_accessory', 'golden accessory')} #FFA000"

            return CharacterBible.model_validate(data)
        except Exception as e:
            logger.warning("Gemini design_character failed (%s). Falling back to offline designer.", e)
            from src.providers.offline import OfflineLLMProvider
            return OfflineLLMProvider().design_character(parsed)

    def plan_story(self, parsed: ParsedPrompt, bible: CharacterBible) -> List[PageBeat]:
        instructions = (
            f"You are writing a 5-page children's storybook outline for protagonist {bible.name} ({bible.species_or_type}).\n"
            f"Original User Prompt: '{parsed.raw_prompt}'\n"
            f"Setting: {parsed.setting}\n"
            f"Theme: {parsed.theme}\n\n"
            "Structure must follow this natural 5-page story arc tailored specifically to the user's prompt:\n"
            "Page 1: Everyday World / Introduction: Meet the hero in their setting, establishing their personality and what starts their day.\n"
            "Page 2: The Call to Adventure / Discovery: The inciting event, spotting a friend in need, or making a surprising discovery.\n"
            "Page 3: The Adventure / Core Action: The hero takes action (e.g. taking flight, exploring the new place, setting off on the rescue).\n"
            "Page 4: The Kindness / Bravery Challenge: Overcoming a gentle hurdle with compassion, teamwork, or courage.\n"
            "Page 5: Heartwarming Resolution: Safe outcome, celebration of success, and a warm takeaway lesson.\n\n"
            "For each page, provide:\n"
            "- page_number (1 to 5)\n"
            "- beat_title (short descriptive title specific to this page)\n"
            "- story_text (2-4 simple, rhythmic sentences, max 45 words, suitable for ages 4-7)\n"
            "- scene_description (detailed visual environment description specific to this story and setting)\n"
            "- character_pose_and_emotion (specific posture, action, and emotion)\n"
            "- setting_details (background details, objects, and props)\n"
            "- color_mood (lighting and palette)\n\n"
            "Return a JSON array of exactly 5 objects. Return JSON ONLY."
        )

        try:
            text = self._call_content(
                contents=[instructions],
                response_mime_type="application/json",
                temperature=0.6,
            )
            data = json.loads(text)
            if isinstance(data, dict) and "pages" in data:
                data = data["pages"]

            # Sanitize word count
            for item in data:
                if isinstance(item, dict) and "story_text" in item:
                    words = item["story_text"].split()
                    if len(words) > 50:
                        item["story_text"] = " ".join(words[:45]) + "."

            pages = [PageBeat.model_validate(item) for item in data]
            if len(pages) != 5:
                raise ValueError(f"Story planner must return exactly 5 pages, got {len(pages)}")
            return pages
        except Exception as e:
            logger.warning("Gemini plan_story failed (%s). Falling back to offline story planner.", e)
            from src.providers.offline import OfflineLLMProvider
            return OfflineLLMProvider().plan_story(parsed, bible)

    def verify_consistency(
        self,
        char_sheet_bytes: bytes,
        page_image_bytes: bytes,
        bible: CharacterBible,
        page_num: int,
    ) -> Tuple[float, List[str]]:
        """Vision QA loop comparing page image against reference character sheet via direct REST."""
        import base64
        import io
        import json
        import urllib.request
        from PIL import Image

        def _compress_for_vision(raw_bytes: bytes) -> str:
            im = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
            im.thumbnail((256, 256), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=85)
            return base64.b64encode(buf.getvalue()).decode("utf-8")

        ref_b64 = _compress_for_vision(char_sheet_bytes)
        page_b64 = _compress_for_vision(page_image_bytes)

        prompt = (
            "You are a strict QA Art Director for an illustrated children's book. "
            f"Compare the Page Illustration (Image 2) against the Character Model Sheet (Image 1) for protagonist {bible.name}.\n"
            f"LOCKED ATTRIBUTES:\n"
            f"- Hair: {bible.face.hair_style_length_color_hex}\n"
            f"- Top garment: {bible.wardrobe.top_garment}\n"
            f"- Bottom garment: {bible.wardrobe.bottom_garment}\n"
            f"- Signature accessory: {bible.wardrobe.signature_accessory}\n"
            f"- Art style: {bible.art_style_lock}\n\n"
            "Evaluate visual consistency on a scale from 0.0 to 10.0.\n"
            "Return a JSON object with:\n"
            "- 'score': float (0.0 to 10.0, passing is >= 8.0)\n"
            "- 'mismatches': list of specific mismatch descriptions (empty list if score >= 8)\n"
            "- 'corrective_feedback': string with instructions for correcting the prompt if score < 8\n"
            "Return JSON ONLY."
        )

        payload = {
            "contents": [{
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": "image/jpeg", "data": ref_b64}},
                    {"inline_data": {"mime_type": "image/jpeg", "data": page_b64}},
                ]
            }],
            "generationConfig": {
                "temperature": 0.2,
                "responseMimeType": "application/json"
            }
        }
        body = json.dumps(payload).encode("utf-8")

        vision_models = [self.vision_model, "gemini-2.5-flash-lite", "gemini-2.5-flash"]
        for vm in vision_models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{vm}:generateContent?key={self.api_key}"
            req = urllib.request.Request(
                url,
                data=body,
                headers={"Content-Type": "application/json", "User-Agent": "StorybookStudio/2.0"},
            )
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    res_data = json.loads(resp.read().decode("utf-8"))
                    text = res_data["candidates"][0]["content"]["parts"][0]["text"]
                    data = json.loads(text)
                    score = float(data.get("score", 8.5))
                    mismatches = data.get("mismatches", [])
                    return score, mismatches
            except Exception as e:
                logger.warning("Gemini Vision REST on '%s' failed (%s). Trying candidate...", vm, e)
                continue

        # If all vision calls fail or time out, raise to trigger programmatic color check
        raise RuntimeError("All Gemini vision calls failed or timed out; delegating to programmatic QA check.")


class GeminiImageProvider(ImageProvider):
    """Google Gemini Imagen image generator."""

    def __init__(self, api_key: str | None = None, model_name: str | None = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "GEMINI_API_KEY is not set. Please add it to your .env file or pass it to GeminiImageProvider."
            )
        from google import genai
        self.client = genai.Client(api_key=self.api_key)
        self.image_model = model_name or os.getenv("GEMINI_IMAGE_MODEL", "imagen-3.0-generate-002")

    def generate_character_sheet(
        self,
        bible: CharacterBible,
        output_path: str,
        seed: int = 42,
    ) -> str:
        from src.prompts import ScenePromptBuilder
        prompt = ScenePromptBuilder.build_character_sheet_prompt(bible)
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        try:
            response = self.client.models.generate_images(
                model=self.image_model,
                prompt=prompt,
                config=dict(
                    number_of_images=1,
                    output_mime_type="image/png",
                    aspect_ratio="1:1",
                ),
            )
            image_bytes = response.generated_images[0].image.image_bytes
            with open(output_path, "wb") as f:
                f.write(image_bytes)
            return output_path
        except Exception as e:
            logger.warning(
                "Gemini Image API is unavailable on this key tier (%s). "
                "Gracefully falling back to deterministic procedural illustrator.",
                e,
            )
            from src.providers.offline import OfflineImageProvider
            return OfflineImageProvider().generate_character_sheet(bible, output_path, seed)

    def generate_page_image(
        self,
        prompt: str,
        char_sheet_path: str,
        output_path: str,
        seed: int = 42,
        corrective_instructions: str = "",
    ) -> str:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        full_prompt = prompt
        if corrective_instructions:
            full_prompt += f"\n\nIMPORTANT CORRECTION: {corrective_instructions}"

        try:
            response = self.client.models.generate_images(
                model=self.image_model,
                prompt=full_prompt,
                config=dict(
                    number_of_images=1,
                    output_mime_type="image/png",
                    aspect_ratio="1:1",
                ),
            )
            image_bytes = response.generated_images[0].image.image_bytes
            with open(output_path, "wb") as f:
                f.write(image_bytes)
            return output_path
        except Exception as e:
            logger.warning(
                "Gemini Image API is unavailable on this key tier (%s). "
                "Gracefully falling back to deterministic procedural illustrator.",
                e,
            )
            from src.providers.offline import OfflineImageProvider
            return OfflineImageProvider().generate_page_image(
                prompt=prompt,
                char_sheet_path=char_sheet_path,
                output_path=output_path,
                seed=seed,
                corrective_instructions=corrective_instructions,
            )
