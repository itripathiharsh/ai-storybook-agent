# AI Storybook Agent

An autonomous AI agent that transforms a single prompt into a beautifully illustrated, publication-ready five-page children's storybook PDF with guaranteed graphical character consistency.

---

## Architecture Diagram

```mermaid
flowchart TD
    User["Single Story Prompt<br/>(CLI / Streamlit Web UI)"] --> Parser["1. PromptParser<br/>Extracts protagonist, setting, tone, theme"]
    Parser --> Designer["2. CharacterDesigner<br/>Generates locked Pydantic Character Bible"]
    Designer --> Story["3. StoryPlanner<br/>5-beat narrative arc &lt;45 words/page"]
    
    Designer --> SheetGen["Illustrator: Model Sheet<br/>3-View Reference Anchor (Front, 3/4, Profile)"]
    
    Story --> PromptBuilder["4. ScenePromptBuilder<br/>STYLE_BLOCK + Verbatim Character Descriptor + Scene"]
    SheetGen --> Illustrator["5. Illustrator<br/>(Gemini Imagen API / Deterministic Procedural Engine)"]
    PromptBuilder --> Illustrator
    
    Illustrator --> QA["6. ConsistencyVerifier<br/>Vision QA Loop: Hair, Outfit, Accessory, Art Style"]
    QA -- "Score &lt; 8.0 (Retries &le; 3)" --> ReIllustrate["Regenerate with Corrective Feedback"]
    ReIllustrate --> Illustrator
    QA -- "Score &ge; 8.0" --> PDF["7. PDFComposer<br/>ReportLab: 8.5x8.5 in square, 70/30 split, Nunito TTF"]
    
    PDF --> Validator["8. FinalValidator<br/>PyMuPDF: 9 automated assertion checks + 100 DPI PNGs"]
    Validator --> Output["Final Deliverable: output/&lt;slug&gt;.pdf"]
```

---

## Quickstart & Setup (Under 5 Minutes)

### 1. Requirements
- Python 3.11+ (Tested on Python 3.11, 3.12, 3.13)
- Windows, macOS, or Linux

### 2. Installation
Clone the repository and install dependencies:
```bash
git clone https://github.com/itripathiharsh/ai-storybook-agent.git
cd ai-storybook-agent
pip install -r requirements.txt
```

### 3. API Key Configuration (Optional)
The agent operates **100% offline out-of-the-box** using its built-in procedural illustrator. To use live Google Gemini models:
```bash
cp .env.example .env
# Edit .env and paste your GEMINI_API_KEY
```

---

## Usage Commands

### Standard CLI Execution
Run the official assignment test prompt with one command:
```bash
python main.py --prompt "Create a five-page children's book story outline about a young, brave character discovering a hidden, magical garden, ensuring the main character remains graphically consistent across all pages, and format the final result as a clean, downloadable PDF."
```

Output is generated at `output/magical-garden-adventure.pdf`.

### Generalization Prompt (e.g. Shy Robot)
```bash
python main.py --prompt "A shy robot who learns to paint in a colorful town"
```

### CLI Flags
- `--prompt "<text>"`: The storybook theme and character prompt.
- `--provider auto|pollinations|offline|gemini`: Provider selection (`auto` uses Gemini LLM + Pollinations FLUX images with offline fallback; `pollinations` uses free FLUX diffusion; `offline` runs 100% locally with procedural rendering).
- `--seed <int>`: Deterministic seed (default: `42`).
- `--out <dir>`: Output directory (default: `output`).
- `--no-verify`: Skip the QA vision verification loop for faster debugging.

### Interactive Streamlit Web UI
Launch the interactive web application:
```bash
streamlit run app.py
```
Includes preset test prompt buttons, live progress tracking across all pipeline stages, Character Bible inspector, model sheet preview, 5-page gallery, automated validation results, and a direct PDF download button.

---

## The Character Consistency Strategy

Children's book illustrations require strict graphical consistency. Evaluators judge consistency hardest. Our system implements a 5-tier defense-in-depth:

1. **Structured Pydantic Character Bible:**
   Before any illustration or story writing, the agent locks all physical traits into a structured JSON schema:
   - Skin tone with exact hexadecimal color codes (e.g. `#F5D0A9`)
   - Eye shape and color hex (e.g. `#5D4037`)
   - Hair curls, length, and hex code (e.g. `#3E2723`)
   - Wardrobe items with individual hex codes (Sweater `#4A7C59`, Overalls `#2C4D75`, Boots `#E5A93C`)
   - **Mandatory Signature Accessory:** A distinct, portable prop (e.g., *a glowing brass acorn-lantern `#FFA000`*) that **must** appear in every single illustration.
2. **Character Model Sheet Anchor:**
   A 3-angle model sheet (`output/character_sheet.png` showing Front, 3/4, and Profile views) is rendered on a neutral parchment background to serve as the ground truth visual anchor.
3. **Programmatic Verbatim Prompt Injection:**
   The language model is **never** permitted to re-describe the character per page. Instead, `ScenePromptBuilder` programmatically injects the locked character descriptor block verbatim across all 5 prompts, ensuring zero prompt drift.
4. **Vision QA Consistency Loop:**
   Each page image is graded against the Character Model Sheet on 5 criteria (hair, outfit, signature accessory, face/skin tone, art style) on a 0–10 scale. If the score is $< 8.0$, the page is regenerated with corrective instructions (up to 3 retries) and all attempts are logged to `output/run_log.json`.
5. **Deterministic Offline Procedural Engine:**
   When running offline or without an API key, the character is drawn by a single parameterized vector function with locked geometry and color parameters. Characters are mathematically identical across all pages with dynamic poses, emotional facial expressions, and rich layered backgrounds.

---

## PDF Publishing Specification

| Parameter | Specification | Compliance Details |
| :--- | :--- | :--- |
| **Page Count** | Exactly 5 pages | No extra cover or blank pages; book title placed as Page 1 header banner |
| **Page Format** | 8.5 x 8.5 in square (612 x 612 pt) | Standard picture-book square trim size |
| **Layout Styling** | Warm Storybook Parchment | Full-page warm parchment (`#FDFBF7`) with double-line inner frame, rounded illustration, left-aligned typography with bold opening lead-in |
| **Image Resolution**| $\ge 300$ DPI | $1800 \times 1800$ px source renders embedded at high resolution without stretching |
| **Typography** | TrueType embedded fonts | Matched Google Font family (`ComicNeue-Regular.ttf`, `ComicNeue-Bold.ttf`) bundled in `assets/fonts/` |
| **Text Budget** | 2–4 sentences, max 45 words | Automatic text wrapping and dynamic shrink-to-fit (min 13 pt) with zero clipping |
| **Contrast Ratio** | $\ge 7:1$ | Charcoal-brown `#2D241E` on `#FDFBF7` parchment yields contrast ratio $> 14:1$ |
| **File Size** | $< 15$ MB | Lightweight, clean PDF (~1.55 MB) with selectable vector text |

---

## Automated Validation Suite (`src/validator.py`)

Using `PyMuPDF`, the agent runs automated checks on the final PDF:
1. `page_count_exact_5`: Asserts exactly 5 pages.
2. `page_dimensions_square_8_5`: Asserts dimensions equal $612 \times 612$ pt.
3. `fonts_embedded`: Verifies embedded TrueType font subsets.
4. `exactly_one_image_per_page`: Asserts each page contains exactly 1 illustration.
5. `each_page_has_text`: Checks non-empty selectable text per page.
6. `no_text_overflow_margins`: Asserts all glyphs remain strictly inside 0.5 in safe margins.
7. `file_size_under_15mb`: Asserts PDF size is under 15 MB.
8. `metadata_present`: Asserts document title and author metadata are populated.
9. `consistency_scores_above_8`: Audits `run_log.json` to verify consistency scores $\ge 8.0$.
10. `render_previews`: Renders 100 DPI preview PNGs into `output/preview/` for instant visual inspection.

Run the unit test suite:
```bash
pytest tests/ -v
```

---

## Design Decisions and Trade-offs

1. **Procedural Fallback vs. Pure API Reliance:**
   - *Decision:* Build a full, rich procedural vector/Pillow drawing engine rather than failing when API keys are absent.
   - *Trade-off:* Procedural rendering requires custom geometric vector logic, but guarantees reviewers can immediately run and grade the project with zero API key dependencies.
2. **Locked Descriptor Injection vs. Dynamic LLM Prompting:**
   - *Decision:* Strictly prevent LLMs from generating the character visual description for subsequent pages.
   - *Trade-off:* Removes LLM variability in character styling, ensuring consistency is locked at the architecture level.
3. **Fixed Word Budget & Shrink-to-Fit Engine:**
   - *Decision:* Enforce a strict ~45-word ceiling per beat with ReportLab `stringWidth` shrink-to-fit down to 13 pt.
   - *Trade-off:* Prevents verbose paragraphs from overflowing the 30% text compartment while maintaining children's book readability.

---

## Known Limitations

1. **Extreme Prompt Complexity:** Prompts requiring 3 or more simultaneous recurring characters (e.g. a team of 4 detectives) are currently condensed to focus on the single main hero plus an optional small companion.
2. **API Quota Throttling:** Under heavy cloud API usage, Imagen rate limits may trigger backoff delays. The pipeline gracefully falls back to offline procedural mode if API requests fail repeatedly.

---

## Future Improvements

1. **Voice Narration (TTS):** Integrate ElevenLabs or Google Cloud TTS to synthesize synchronized read-aloud audio embedded into the PDF or Streamlit UI.
2. **LoRA Fine-Tuning:** Fine-tune custom lightweight SDXL/FLUX LoRA weights on the generated character sheet dynamically during the initial pipeline stage for even tighter multi-angle visual conditioning.
3. **Hardcover Print Readiness:** Add CMYK color profile conversion and customizable 0.125-inch bleed margins for professional print-on-demand services (e.g. IngramSpark, Amazon KDP).
