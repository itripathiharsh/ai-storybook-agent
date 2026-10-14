"""Storybook Studio - Modern Children's Book Creator Web Application.

Pixel-perfect recreation of the Storybook Studio design system with
two-column dashboard layout, real-time generation progress tracking,
consistent character model sheet preview, and 5-page visual storybook cards.
"""

from __future__ import annotations

import base64
import json
import logging
import os
from pathlib import Path
import streamlit as st
from PIL import Image

from src.pipeline import StorybookPipeline
from src.state import BookState, CharacterBible, PageBeat
from src.validator import FinalValidator

# ---------------------------------------------------------------------------
# Streamlit Page Setup
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Storybook Studio",
    page_icon="📖",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------------------------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------------------------
def img_to_b64(path: str) -> str:
    """Convert local image file to base64 Data URI for clean HTML rendering."""
    if not path or not os.path.exists(path):
        return ""
    try:
        ext = os.path.splitext(path)[1].lower().replace(".", "")
        mime = "jpeg" if ext in ["jpg", "jpeg"] else "png"
        with open(path, "rb") as f:
            encoded = base64.b64encode(f.read()).decode("utf-8")
        return f"data:image/{mime};base64,{encoded}"
    except Exception:
        return ""


def get_pdf_bytes(pdf_path: str) -> bytes:
    """Read PDF bytes safely."""
    if os.path.exists(pdf_path):
        with open(pdf_path, "rb") as f:
            return f.read()
    return b""


def extract_character_views(sheet_path: str, output_dir: str = "output") -> list[str]:
    """Crops the 3 distinct character poses from the model sheet with perfect framing."""
    views = []
    if not sheet_path or not os.path.exists(sheet_path):
        return views
    try:
        im = Image.open(sheet_path)
        w, h = im.size
        # Calibrated coordinates for 3-figure model sheet or single character portrait
        if w >= 1000 and h >= 1000:
            # 3-view turnaround model sheet: crop each figure cleanly head-to-toe
            y0, y1 = int(h * (550 / 1800)), int(h * (1420 / 1800))
            v1 = im.crop((int(w * (120 / 1800)), y0, int(w * (680 / 1800)), y1))
            v2 = im.crop((int(w * (680 / 1800)), y0, int(w * (1160 / 1800)), y1))
            v3 = im.crop((int(w * (1160 / 1800)), y0, int(w * (1680 / 1800)), y1))
            cropped_list = [v1, v2, v3]
        else:
            # Single character portrait: do not slice into vertical strips!
            v1 = im
            v2 = im.crop((int(w * 0.08), int(h * 0.05), int(w * 0.92), int(h * 0.85)))
            v3 = im.crop((int(w * 0.15), int(h * 0.02), int(w * 0.85), int(h * 0.70)))
            cropped_list = [v1, v2, v3]

        view_dir = os.path.join(output_dir, "character_views")
        os.makedirs(view_dir, exist_ok=True)
        for i, v in enumerate(cropped_list, 1):
            vp = os.path.join(view_dir, f"view_{i}.png")
            v.save(vp)
            views.append(vp)
        return views
    except Exception:
        return [sheet_path, sheet_path, sheet_path]


# ---------------------------------------------------------------------------
# Presets and Session State Initialization
# ---------------------------------------------------------------------------
PRESET_PROMPTS = [
    "Create a five-page children's book story about a young, brave character discovering a hidden, magical garden, with talking flowers and a friendly creature.",
    "Create a five-page children's book story about a shy, lovable little robot who discovers a colorful paint set and teaches the town how to express their feelings.",
    "Create a five-page children's book story about a curious woodland hedgehog who embarks on a nighttime quest to help a lost baby firefly find its family.",
]

if "prompt_idx" not in st.session_state:
    st.session_state["prompt_idx"] = 0

if "user_prompt" not in st.session_state:
    st.session_state["user_prompt"] = PRESET_PROMPTS[0]

if "generated_state" not in st.session_state:
    st.session_state["generated_state"] = None
    st.session_state["validation_result"] = None

if "progress_stages" not in st.session_state:
    st.session_state["progress_stages"] = {
        "outline": "pending",
        "character": "pending",
        "illustrations": "pending",
        "pdf": "pending",
    }

# ---------------------------------------------------------------------------
# Custom CSS Design System (Exact Match for Storybook Studio UI)
# ---------------------------------------------------------------------------
st.markdown(
    """
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Caveat:wght@600;700&family=Outfit:wght@500;600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">

    <style>
    /* Global Base */
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, sans-serif;
        color: #2D3748;
    }
    
    .stApp {
        background-color: #FAF8F5 !important;
    }

    /* Top Navigation Header */
    .header-banner {
        background: #FFFFFF;
        border: 1.5px solid #EDE7DC;
        border-radius: 24px;
        padding: 1.2rem 2.2rem;
        margin-bottom: 1.6rem;
        display: flex;
        justify-content: space-between;
        align-items: center;
        box-shadow: 0 4px 20px rgba(90, 60, 30, 0.04);
        position: relative;
        overflow: hidden;
    }
    .brand-left {
        display: flex;
        align-items: center;
        gap: 18px;
    }
    .brand-logo-img {
        width: 62px;
        height: 62px;
        border-radius: 14px;
        object-fit: cover;
        box-shadow: 0 4px 12px rgba(224, 122, 95, 0.2);
    }
    .brand-title {
        font-family: 'Outfit', sans-serif;
        font-size: 2.3rem;
        font-weight: 800;
        margin: 0;
        line-height: 1.1;
        letter-spacing: -0.02em;
    }
    .title-dark {
        color: #242E3E;
    }
    .title-caramel {
        color: #C86D49;
    }
    .brand-subtitle {
        font-size: 0.95rem;
        color: #64748B;
        margin-top: 5px;
        font-weight: 500;
    }
    .hero-art-container {
        display: flex;
        align-items: center;
        gap: 16px;
    }
    .hero-art-img {
        height: 100px;
        border-radius: 16px;
        box-shadow: 0 4px 14px rgba(0,0,0,0.08);
        border: 1.5px solid #F1EADF;
    }
    .hero-quote {
        font-family: 'Caveat', cursive;
        font-size: 1.35rem;
        color: #3B4B5E;
        line-height: 1.25;
        text-align: right;
        transform: rotate(-2deg);
        max-width: 170px;
        font-weight: 700;
    }

    /* Card Panels */
    .panel-card {
        background: #FFFFFF;
        border: 1.5px solid #EFE9DE;
        border-radius: 20px;
        padding: 1.6rem;
        box-shadow: 0 4px 20px rgba(70, 50, 30, 0.03);
        margin-bottom: 1.4rem;
    }
    .panel-header {
        font-family: 'Outfit', sans-serif;
        font-size: 1.3rem;
        font-weight: 700;
        color: #1E293B;
        display: flex;
        align-items: center;
        gap: 8px;
        margin-bottom: 4px;
    }
    .panel-desc {
        font-size: 0.88rem;
        color: #64748B;
        line-height: 1.5;
        margin-bottom: 1.2rem;
    }

    /* Prompt header row */
    .prompt-label-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 6px;
    }
    .prompt-label {
        font-size: 0.92rem;
        font-weight: 700;
        color: #334155;
    }

    /* Feature Highlights under CTA */
    .features-row {
        display: flex;
        justify-content: space-between;
        gap: 8px;
        margin-top: 1.2rem;
        padding-top: 1rem;
        border-top: 1px dashed #E2D9CC;
    }
    .feature-item {
        flex: 1;
        text-align: center;
        padding: 6px 4px;
    }
    .feature-icon {
        font-size: 1.4rem;
        margin-bottom: 3px;
    }
    .feature-text {
        font-size: 0.76rem;
        font-weight: 600;
        color: #64748B;
        line-height: 1.2;
    }

    /* Progress Checklist Card */
    .progress-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 9px 0;
        border-bottom: 1px solid #F1ECE3;
    }
    .progress-row:last-child {
        border-bottom: none;
    }
    .progress-label {
        display: flex;
        align-items: center;
        gap: 10px;
        font-size: 0.92rem;
        font-weight: 600;
        color: #334155;
    }
    .status-badge {
        font-size: 0.82rem;
        font-weight: 700;
        padding: 3px 10px;
        border-radius: 20px;
    }
    .status-completed {
        color: #236B36;
        background: #E8F5E9;
    }
    .status-progress {
        color: #B45309;
        background: #FEF3C7;
    }
    .status-pending {
        color: #94A3B8;
        background: #F1F5F9;
    }

    /* Character 3-View Preview */
    .char-preview-container {
        display: flex;
        gap: 10px;
        justify-content: space-between;
        margin-top: 0.8rem;
    }
    .char-thumb-box {
        flex: 1;
        background: #FFF9F2;
        border: 1.5px solid #EBDCC6;
        border-radius: 14px;
        padding: 6px;
        text-align: center;
    }
    .char-thumb-img {
        width: 100%;
        height: 125px;
        object-fit: contain;
        border-radius: 8px;
    }
    .char-view-label {
        font-size: 0.72rem;
        font-weight: 700;
        color: #8C6246;
        margin-top: 4px;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }

    /* Right Column Storybook Gallery */
    .gallery-header-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 1.2rem;
    }
    .gallery-title {
        font-family: 'Outfit', sans-serif;
        font-size: 1.7rem;
        font-weight: 800;
        color: #1E293B;
        margin: 0;
    }
    .gallery-subtitle {
        font-size: 0.92rem;
        color: #64748B;
        margin-top: 3px;
    }

    /* Story Page Cards */
    .story-card-box {
        background: #FFFFFF;
        border: 1.5px solid #EDE6DB;
        border-radius: 18px;
        padding: 12px;
        box-shadow: 0 4px 18px rgba(70, 50, 30, 0.04);
        margin-bottom: 1.2rem;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .story-card-box:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(70, 50, 30, 0.08);
    }
    .story-card-img {
        width: 100%;
        border-radius: 12px;
        object-fit: cover;
        border: 1px solid #EFEAE0;
        display: block;
        margin-bottom: 10px;
    }
    .story-card-page-num {
        font-size: 0.78rem;
        font-weight: 700;
        color: #8C735A;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 2px;
    }
    .story-card-title {
        font-family: 'Outfit', sans-serif;
        font-size: 1.12rem;
        font-weight: 700;
        color: #1E293B;
        margin-bottom: 6px;
        line-height: 1.2;
    }
    .story-card-text {
        font-size: 0.86rem;
        color: #475569;
        line-height: 1.55;
    }

    /* Generate CTA Button Styling */
    div.stButton > button[kind="primary"] {
        background-color: #1F5736 !important;
        color: #FFFFFF !important;
        font-family: 'Outfit', sans-serif !important;
        font-weight: 700 !important;
        font-size: 1.15rem !important;
        padding: 0.75rem 1.5rem !important;
        border-radius: 14px !important;
        border: none !important;
        box-shadow: 0 6px 18px rgba(31, 87, 54, 0.25) !important;
        transition: all 0.2s ease !important;
        width: 100% !important;
    }
    div.stButton > button[kind="primary"]:hover {
        background-color: #164027 !important;
        transform: translateY(-1px) !important;
        box-shadow: 0 8px 22px rgba(31, 87, 54, 0.35) !important;
    }

    /* Secondary buttons */
    div.stButton > button[kind="secondary"] {
        border-radius: 20px !important;
        font-size: 0.8rem !important;
        padding: 4px 14px !important;
        border: 1px solid #DFD5C6 !important;
        background: #FDFBF7 !important;
        color: #5A4332 !important;
        font-weight: 600 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Header Banner
# ---------------------------------------------------------------------------
logo_b64 = img_to_b64("assets/storybook_logo.jpg")
banner_b64 = img_to_b64("assets/hero_banner.jpg")

st.markdown(
    f"""
    <div class="header-banner">
        <div class="brand-left">
            <img src="{logo_b64}" class="brand-logo-img" alt="Logo"/>
            <div>
                <h1 class="brand-title">
                    <span class="title-dark">Storybook</span> <span class="title-caramel">Studio</span>
                </h1>
                <div class="brand-subtitle">
                    Turn a simple idea into a beautifully illustrated 5-page children's book.
                </div>
            </div>
        </div>
        <div class="hero-art-container">
            <div class="hero-quote">
                Big adventures<br/>start with<br/>a single idea...
            </div>
            <img src="{banner_b64}" class="hero-art-img" alt="Fairytale Banner"/>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Unified State Resolution (Main Character & Storybook Pages Locked Together)
# ---------------------------------------------------------------------------
active_state = st.session_state.get("generated_state")
display_state = active_state

if not display_state:
    for candidate_dir in ["output", "sample_output"]:
        bible_f = os.path.join(candidate_dir, "character_bible.json")
        story_f = os.path.join(candidate_dir, "story_outline.json")
        sheet_f = os.path.join(candidate_dir, "character_sheet.png")
        if os.path.exists(bible_f) and os.path.exists(story_f) and os.path.exists(sheet_f):
            try:
                with open(bible_f, "r", encoding="utf-8") as f:
                    b_data = json.load(f)
                with open(story_f, "r", encoding="utf-8") as f:
                    beats = json.load(f)
                pdf_f = None
                if os.path.exists(candidate_dir):
                    for fname in os.listdir(candidate_dir):
                        if fname.endswith(".pdf"):
                            pdf_f = os.path.join(candidate_dir, fname)
                            break
                display_state = BookState(
                    prompt=st.session_state["user_prompt"],
                    character_bible=CharacterBible.model_validate(b_data),
                    pages=[PageBeat.model_validate(b) for b in beats],
                    pdf_path=pdf_f,
                    character_sheet_path=sheet_f,
                    output_dir=candidate_dir,
                )
                break
            except Exception:
                pass

# ---------------------------------------------------------------------------
# Two-Column Dashboard Layout
# ---------------------------------------------------------------------------
left_col, right_col = st.columns([1, 1.75], gap="large")

# ===========================================================================
# LEFT COLUMN: Control & Status Panel
# ===========================================================================
with left_col:
    # -------------------------------------------------------------
    # CARD 1: Create Your Story
    # -------------------------------------------------------------
    st.markdown(
        """
        <div class="panel-card" style="padding-bottom: 1.2rem;">
            <div class="panel-header">🍃 Create Your Story</div>
            <div class="panel-desc">
                Describe the story you want to create. The AI will generate a 5-page
                illustrated children's book with a consistent main character.
            </div>
        """,
        unsafe_allow_html=True,
    )

    # Prompt Label & "Try an example" button row
    p_col1, p_col2 = st.columns([2, 1.2])
    with p_col1:
        st.markdown("<div class='prompt-label'>Your story prompt</div>", unsafe_allow_html=True)
    with p_col2:
        if st.button("Try an example", use_container_width=True):
            st.session_state["prompt_idx"] = (st.session_state["prompt_idx"] + 1) % len(PRESET_PROMPTS)
            st.session_state["user_prompt"] = PRESET_PROMPTS[st.session_state["prompt_idx"]]
            st.rerun()

    prompt_text = st.text_area(
        "Story prompt",
        value=st.session_state["user_prompt"],
        height=100,
        label_visibility="collapsed",
        max_chars=1000,
    )
    st.session_state["user_prompt"] = prompt_text

    # Character counter
    st.markdown(
        f"<div style='text-align: right; font-size: 0.78rem; color: #94A3B8; margin-top: -6px; margin-bottom: 14px;'>{len(prompt_text)}/1000</div>",
        unsafe_allow_html=True,
    )

    # Optional Settings Expandable
    with st.expander("⚙️ Optional Settings", expanded=True):
        opt_col1, opt_col2 = st.columns(2)
        with opt_col1:
            art_style = st.selectbox(
                "Art Style",
                options=[
                    "Watercolor (Children's Book)",
                    "Whimsical Gouache & Wash",
                    "Digital Picture Book",
                    "Classic Fairy Tale",
                ],
                index=0,
            )
        with opt_col2:
            character_gender = st.selectbox(
                "Main Character",
                options=[
                    "Auto (Let AI decide)",
                    "Brave Girl",
                    "Curious Boy",
                    "Woodland Creature",
                    "Lovable Robot",
                ],
                index=0,
            )

        provider_choice = "pollinations"
        st.markdown(
            """
            <div style="background: #F1F5F9; border: 1px solid #E2E8F0; border-radius: 10px; padding: 8px 12px; margin-top: 6px; font-size: 0.82rem; color: #334155; font-weight: 600; display: flex; align-items: center; gap: 8px;">
                <span>✨</span>
                <span>Dedicated Engine: <strong>Pollinations AI (Online Diffusion)</strong></span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Big Green CTA Button
    generate_clicked = st.button("✨ Generate Storybook  ➔", type="primary", use_container_width=True)

    # 3 Feature highlights under CTA
    st.markdown(
        """
        <div class="features-row">
            <div class="feature-item">
                <div class="feature-icon">📖</div>
                <div class="feature-text">5 illustrated<br/>pages</div>
            </div>
            <div class="feature-item">
                <div class="feature-icon">☺️</div>
                <div class="feature-text">Consistent<br/>main character</div>
            </div>
            <div class="feature-item">
                <div class="feature-icon">📄</div>
                <div class="feature-text">Downloadable<br/>PDF</div>
            </div>
        </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # -------------------------------------------------------------
    # CARD 2: Generation Progress
    # -------------------------------------------------------------
    stages = st.session_state["progress_stages"]
    st.markdown(
        f"""
        <div class="panel-card">
            <div class="panel-header">🔄 Generation Progress</div>
            <div class="progress-row">
                <div class="progress-label">
                    <span>{'✔' if stages['outline'] == 'completed' else '○'}</span>
                    <span>Creating story outline</span>
                </div>
                <div class="status-badge {'status-completed' if stages['outline'] == 'completed' else ('status-progress' if stages['outline'] == 'running' else 'status-pending')}">
                    {'Completed' if stages['outline'] == 'completed' else ('In progress...' if stages['outline'] == 'running' else 'Pending')}
                </div>
            </div>
            <div class="progress-row">
                <div class="progress-label">
                    <span>{'✔' if stages['character'] == 'completed' else '○'}</span>
                    <span>Designing main character</span>
                </div>
                <div class="status-badge {'status-completed' if stages['character'] == 'completed' else ('status-progress' if stages['character'] == 'running' else 'status-pending')}">
                    {'Completed' if stages['character'] == 'completed' else ('In progress...' if stages['character'] == 'running' else 'Pending')}
                </div>
            </div>
            <div class="progress-row">
                <div class="progress-label">
                    <span>{'✔' if stages['illustrations'] == 'completed' else '○'}</span>
                    <span>Generating illustrations</span>
                </div>
                <div class="status-badge {'status-completed' if stages['illustrations'] == 'completed' else ('status-progress' if stages['illustrations'] == 'running' else 'status-pending')}">
                    {'5/5 completed' if stages['illustrations'] == 'completed' else ('Generating...' if stages['illustrations'] == 'running' else 'Pending')}
                </div>
            </div>
            <div class="progress-row">
                <div class="progress-label">
                    <span>{'✔' if stages['pdf'] == 'completed' else '○'}</span>
                    <span>Building PDF</span>
                </div>
                <div class="status-badge {'status-completed' if stages['pdf'] == 'completed' else ('status-progress' if stages['pdf'] == 'running' else 'status-pending')}">
                    {'Completed' if stages['pdf'] == 'completed' else ('Compiling...' if stages['pdf'] == 'running' else 'Pending')}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # -------------------------------------------------------------
    # CARD 3: Main Character Model Sheet Preview
    # -------------------------------------------------------------
    char_sheet_exists = False
    v1_b64, v2_b64, v3_b64 = "", "", ""
    char_name = "Character"

    sheet_p = display_state.character_sheet_path if display_state else None
    if not sheet_p or not os.path.exists(sheet_p):
        for candidate_p in [os.path.join("sample_output", "character_sheet.png"), os.path.join("output", "character_sheet.png")]:
            if os.path.exists(candidate_p):
                sheet_p = candidate_p
                break

    if sheet_p and os.path.exists(sheet_p):
        char_sheet_exists = True
        target_dir = display_state.output_dir if display_state else "output"
        views = extract_character_views(sheet_p, target_dir)
        if len(views) >= 3:
            v1_b64 = img_to_b64(views[0])
            v2_b64 = img_to_b64(views[1])
            v3_b64 = img_to_b64(views[2])
        if display_state and display_state.character_bible:
            char_name = display_state.character_bible.name

    st.markdown(
        f"""
        <div class="panel-card">
            <div class="panel-header">👤 Main Character</div>
            <div class="panel-desc" style="margin-bottom: 0.6rem;">
                Your story's main character (kept consistent across all pages)
            </div>
            <div class="char-preview-container">
                <div class="char-thumb-box">
                    <img src="{v1_b64 if v1_b64 else logo_b64}" class="char-thumb-img" alt="Front"/>
                    <div class="char-view-label">Front View</div>
                </div>
                <div class="char-thumb-box">
                    <img src="{v2_b64 if v2_b64 else logo_b64}" class="char-thumb-img" alt="Side"/>
                    <div class="char-view-label">3/4 View</div>
                </div>
                <div class="char-thumb-box">
                    <img src="{v3_b64 if v3_b64 else logo_b64}" class="char-thumb-img" alt="Profile"/>
                    <div class="char-view-label">Action View</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ===========================================================================
# GENERATION EXECUTION HANDLER
# ===========================================================================
if generate_clicked:
    st.session_state["progress_stages"] = {
        "outline": "running",
        "character": "pending",
        "illustrations": "pending",
        "pdf": "pending",
    }

    def update_progress(stage_name: str, pct: float):
        if pct >= 0.10 and pct < 0.25:
            st.session_state["progress_stages"]["outline"] = "completed"
            st.session_state["progress_stages"]["character"] = "running"
        elif pct >= 0.25 and pct < 0.55:
            st.session_state["progress_stages"]["character"] = "completed"
            st.session_state["progress_stages"]["illustrations"] = "running"
        elif pct >= 0.70 and pct < 0.85:
            st.session_state["progress_stages"]["illustrations"] = "completed"
            st.session_state["progress_stages"]["pdf"] = "running"
        elif pct >= 0.95:
            st.session_state["progress_stages"]["pdf"] = "completed"

    try:
        pipeline = StorybookPipeline(
            provider_mode=provider_choice,
            output_dir="output",
            seed=42,
            verify_enabled=True,
            on_progress=update_progress,
        )
        with st.spinner("Creating your storybook..."):
            gen_state, val_result = pipeline.run(prompt_text)
            st.session_state["generated_state"] = gen_state
            st.session_state["validation_result"] = val_result
            st.session_state["progress_stages"] = {
                "outline": "completed",
                "character": "completed",
                "illustrations": "completed",
                "pdf": "completed",
            }
            st.rerun()
    except Exception as e:
        st.error(f"Generation error: {e}")


# ===========================================================================
# RIGHT COLUMN: "Your Storybook" Gallery
# ===========================================================================
with right_col:
    # Header Row: Title on Left, Download PDF Button on Right
    d_col1, d_col2 = st.columns([2, 1.3])
    with d_col1:
        st.markdown(
            """
            <div class="gallery-title">📖 Your Storybook</div>
            <div class="gallery-subtitle">
                Here is your 5-page illustrated story based on your prompt.
            </div>
            """,
            unsafe_allow_html=True,
        )

    with d_col2:
        pdf_path = display_state.pdf_path if display_state else "output/magical-garden-adventure.pdf"
        if not os.path.exists(pdf_path):
            pdf_path = "sample_output/magical-garden-adventure.pdf"

        if os.path.exists(pdf_path):
            with open(pdf_path, "rb") as f:
                pdf_data = f.read()

            st.download_button(
                label="📥 Download PDF",
                data=pdf_data,
                file_name=os.path.basename(pdf_path),
                mime="application/pdf",
                use_container_width=True,
            )
            st.markdown(
                "<div style='text-align: center; font-size: 0.76rem; color: #64748B; margin-top: -8px;'>A beautifully formatted 5-page book</div>",
                unsafe_allow_html=True,
            )
        else:
            st.button("📥 Download PDF (Generate First)", disabled=True, use_container_width=True)

    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)

    # -------------------------------------------------------------
    # Storybook Cards Grid (Row 1: 3 Cards, Row 2: 2 Cards)
    # -------------------------------------------------------------
    pages = display_state.pages if display_state else []

    if len(pages) >= 5:
        # ROW 1: Page 1, Page 2, Page 3 (3 Columns)
        r1_col1, r1_col2, r1_col3 = st.columns(3)

        for col, page_idx in zip([r1_col1, r1_col2, r1_col3], [0, 1, 2]):
            p = pages[page_idx]
            img_p = p.image_path or os.path.join(display_state.output_dir, f"page_{p.page_number}.png")
            if not os.path.exists(img_p):
                img_p = os.path.join("sample_output", f"page_{p.page_number}.png")
            b64_img = img_to_b64(img_p)

            with col:
                st.markdown(
                    f"""
                    <div class="story-card-box">
                        <img src="{b64_img}" class="story-card-img" alt="Page {p.page_number}"/>
                        <div class="story-card-page-num">Page {p.page_number}</div>
                        <div class="story-card-title">{p.beat_title}</div>
                        <div class="story-card-text">{p.story_text}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        # ROW 2: Page 4, Page 5 (2 Columns - Wider format)
        r2_col1, r2_col2 = st.columns(2)

        for col, page_idx in zip([r2_col1, r2_col2], [3, 4]):
            p = pages[page_idx]
            img_p = p.image_path or os.path.join(display_state.output_dir, f"page_{p.page_number}.png")
            if not os.path.exists(img_p):
                img_p = os.path.join("sample_output", f"page_{p.page_number}.png")
            b64_img = img_to_b64(img_p)

            with col:
                st.markdown(
                    f"""
                    <div class="story-card-box">
                        <img src="{b64_img}" class="story-card-img" style="height: 220px;" alt="Page {p.page_number}"/>
                        <div class="story-card-page-num">Page {p.page_number}</div>
                        <div class="story-card-title">{p.beat_title}</div>
                        <div class="story-card-text">{p.story_text}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
    else:
        st.info("Your 5-page storybook will appear here once generated. Click **✨ Generate Storybook** on the left to start!")

    # -------------------------------------------------------------
    # Collapsible Technical Inspection Tabs
    # -------------------------------------------------------------
    with st.expander("🔍 Technical Audit Inspector (PDF Viewer & PyMuPDF 9-Point Verification)", expanded=False):
        tab_pdf, tab_audit, tab_json = st.tabs(["Embedded PDF", "PyMuPDF Audit", "Character Bible JSON"])

        with tab_pdf:
            if os.path.exists(pdf_path):
                with open(pdf_path, "rb") as f:
                    base64_pdf = base64.b64encode(f.read()).decode("utf-8")
                st.markdown(
                    f'<iframe src="data:application/pdf;base64,{base64_pdf}#view=FitH" width="100%" height="650" type="application/pdf" style="border: 1.5px solid #E2D5BF; border-radius: 14px;"></iframe>',
                    unsafe_allow_html=True,
                )
            else:
                st.info("PDF will be available after generation.")

        with tab_audit:
            val_res = st.session_state.get("validation_result")
            if not val_res and os.path.exists("sample_output/validation_report.md"):
                with open("sample_output/validation_report.md", "r", encoding="utf-8") as f:
                    st.markdown(f.read())
            elif val_res:
                st.markdown(val_res.to_markdown())
            else:
                st.info("Validation report will be generated after book creation.")

        with tab_json:
            if display_state and display_state.character_bible:
                st.json(display_state.character_bible.model_dump())
            else:
                st.info("Character Bible data not yet available.")
