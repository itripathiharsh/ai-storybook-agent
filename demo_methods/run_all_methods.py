"""Comprehensive Showcase of Modern Open-Source Vector, Animation, and Character Methods.

Generates:
1. DiceBear Vector Character Archetypes (Adventurer, Lorelei, Avataaars, Bottts, Micah, Personas)
2. Rich Procedural Vector Scene Compositions (Metropolis City & Magical Garden)
3. COMBINED HYBRID PIPELINE (DiceBear character composited inside rich vector scenes with dynamic lighting)
4. Smooth 2D Vector Animations (Hovering hero with moving clouds & fluttering cape -> GIF & WebP)
5. Extracted Animation Keyframes (PNGs for quick preview)
6. Interactive HTML Viewer for side-by-side comparison
"""

from __future__ import annotations

import io
import math
import os
import urllib.parse
import urllib.request
import resvg_py
from PIL import Image

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generated_samples")
os.makedirs(OUT_DIR, exist_ok=True)


# ===========================================================================
# 1. DiceBear Vector Character Generation (SVG -> High-Res PNG)
# ===========================================================================
def generate_dicebear_avatars() -> dict[str, tuple[str, str, str]]:
    print("--- [Method 1] Generating DiceBear Vector Characters ---")
    styles = {
        "adventurer_hero": ("adventurer", "seed=CaptainComet"),
        "lorelei_hero": ("lorelei", "seed=SuperSammy"),
        "avataaars_hero": ("avataaars", "seed=HeroKid"),
        "bottts_robot": ("bottts", "seed=GizmoSpark"),
        "micah_hero": ("micah", "seed=LeoExplorer"),
        "personas_hero": ("personas", "seed=StoryHero"),
    }

    results = {}
    for name, (style, params) in styles.items():
        url = f"https://api.dicebear.com/9.x/{style}/svg?{params}&size=512"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "StorybookStudio/2.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                svg_data = resp.read().decode("utf-8")

            # Save SVG
            svg_path = os.path.join(OUT_DIR, f"{name}.svg")
            with open(svg_path, "w", encoding="utf-8") as f:
                f.write(svg_data)

            # Render crisp 512x512 PNG via resvg
            png_bytes = resvg_py.svg_to_bytes(svg_data)
            png_path = os.path.join(OUT_DIR, f"{name}.png")
            with open(png_path, "wb") as f:
                f.write(png_bytes)

            print(f"  [OK] Created {name}.png ({len(png_bytes)} bytes)")
            results[name] = (svg_path, png_path, svg_data)
        except Exception as e:
            print(f"  [ERROR] Error creating {name}: {e}")

    return results


def extract_svg_content(svg_data: str) -> str:
    """Extract clean inner SVG content suitable for embedding inside <g> tags."""
    if not svg_data:
        return ""
    start = svg_data.find(">")
    end = svg_data.rfind("</svg>")
    if start != -1 and end != -1:
        return svg_data[start + 1 : end]
    return svg_data


# ===========================================================================
# 2. Rich Procedural Vector Scenes
# ===========================================================================
def build_metropolis_scene(inner_char_svg: str = "", filename: str = "scene_metropolis.png", title: str = "CAPTAIN COMET SOARS") -> str:
    """Metropolis Sunset vector composition with building lights, clouds, and storybook card."""
    char_block = ""
    if inner_char_svg:
        char_block = f"""
        <g transform="translate(205, 175) scale(0.40)">
            {inner_char_svg}
        </g>
        """
    else:
        # Fallback stylized superhero vector
        char_block = """
        <g transform="translate(245, 170)">
            <circle cx="60" cy="60" r="42" fill="#FCE0C9" />
            <path d="M 18 55 Q 10 20 50 15 Q 90 10 102 45 Q 105 70 95 75 Q 85 45 70 40 Q 40 40 25 70 Z" fill="#263238" />
            <circle cx="45" cy="58" r="5" fill="#37474F" />
            <circle cx="75" cy="58" r="5" fill="#37474F" />
            <circle cx="47" cy="56" r="1.5" fill="#FFFFFF" />
            <circle cx="77" cy="56" r="1.5" fill="#FFFFFF" />
            <path d="M 50 74 Q 60 84 70 74" stroke="#D84315" stroke-width="3" fill="none" stroke-linecap="round" />
            <path d="M 30 100 L 90 100 L 80 180 L 40 180 Z" fill="#1565C0" />
            <polygon points="60,110 75,125 60,145 45,125" fill="#FFD600" />
            <text x="60" y="132" font-family="Arial, sans-serif" font-size="14" font-weight="bold" fill="#D50000" text-anchor="middle">S</text>
        </g>
        """

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="612" height="612" viewBox="0 0 612 612">
      <defs>
        <linearGradient id="skyGrad" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stop-color="#1A2A6C" />
          <stop offset="45%" stop-color="#B21F1F" />
          <stop offset="100%" stop-color="#FDBB2D" />
        </linearGradient>
        <linearGradient id="bldg1" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stop-color="#141E30" />
          <stop offset="100%" stop-color="#243B55" />
        </linearGradient>
        <linearGradient id="bldg2" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stop-color="#0F2027" />
          <stop offset="100%" stop-color="#203A43" />
        </linearGradient>
        <linearGradient id="capeGrad" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stop-color="#FF1744" />
          <stop offset="100%" stop-color="#B71C1C" />
        </linearGradient>
      </defs>

      <!-- Sky Background -->
      <rect width="612" height="612" rx="20" fill="url(#skyGrad)" />

      <!-- Glowing Sun -->
      <circle cx="306" cy="420" r="130" fill="#FFE082" opacity="0.65" />

      <!-- Distant City Skyline Silhouettes -->
      <g opacity="0.55">
        <rect x="40" y="320" width="60" height="200" fill="#111A2E" />
        <rect x="90" y="280" width="50" height="240" fill="#1A253C" />
        <polygon points="115,220 90,280 140,280" fill="#1A253C" />
        <rect x="130" y="340" width="70" height="180" fill="#111A2E" />
        <rect x="420" y="290" width="75" height="230" fill="#1A253C" />
        <polygon points="457,230 420,290 495,290" fill="#1A253C" />
        <rect x="480" y="330" width="65" height="190" fill="#111A2E" />
      </g>

      <!-- Foreground Skyscrapers with Lit Windows -->
      <g opacity="0.95">
        <rect x="10" y="370" width="95" height="242" fill="url(#bldg1)" rx="4" />
        <circle cx="35" cy="400" r="4" fill="#FFE57F" opacity="0.8" />
        <circle cx="55" cy="400" r="4" fill="#FFE57F" opacity="0.8" />
        <circle cx="75" cy="400" r="4" fill="#FFE57F" opacity="0.8" />
        <circle cx="35" cy="430" r="4" fill="#FFE57F" opacity="0.8" />
        <circle cx="55" cy="430" r="4" fill="#FFE57F" opacity="0.8" />
        <circle cx="75" cy="430" r="4" fill="#FFE57F" opacity="0.8" />

        <rect x="470" y="350" width="120" height="262" fill="url(#bldg2)" rx="4" />
        <circle cx="500" cy="380" r="4" fill="#FFD54F" opacity="0.85" />
        <circle cx="530" cy="380" r="4" fill="#FFD54F" opacity="0.85" />
        <circle cx="560" cy="380" r="4" fill="#FFD54F" opacity="0.85" />
        <circle cx="500" cy="410" r="4" fill="#FFD54F" opacity="0.85" />
        <circle cx="530" cy="410" r="4" fill="#FFD54F" opacity="0.85" />
        <circle cx="560" cy="410" r="4" fill="#FFD54F" opacity="0.85" />
      </g>

      <!-- Soft Clouds -->
      <g fill="#FFFFFF" opacity="0.32">
        <ellipse cx="140" cy="180" rx="90" ry="24" />
        <ellipse cx="180" cy="165" rx="55" ry="30" />
        <ellipse cx="480" cy="140" rx="80" ry="20" />
        <ellipse cx="510" cy="130" rx="45" ry="24" />
      </g>

      <!-- Fluttering Red Hero Cape -->
      <path d="M 230 250 Q 150 290 120 380 Q 210 350 270 290 Z" fill="url(#capeGrad)" opacity="0.95" />
      <path d="M 235 255 Q 160 300 135 390 Q 215 360 275 295 Z" fill="#D50000" opacity="0.4" />

      <!-- Speed Wind Trails -->
      <path d="M 90 270 Q 220 260 250 250" stroke="#FFF" stroke-width="3" stroke-dasharray="12,8" opacity="0.55" fill="none" />
      <path d="M 80 295 Q 210 285 240 275" stroke="#FFE082" stroke-width="2.5" stroke-dasharray="8,6" opacity="0.65" fill="none" />

      <!-- Character -->
      {char_block}

      <!-- Storybook Card Overlay -->
      <rect x="36" y="475" width="540" height="100" rx="14" fill="#FFFFFF" opacity="0.94" stroke="#E2E8F0" stroke-width="1.5" />
      <text x="56" y="504" font-family="Arial, sans-serif" font-size="13" font-weight="bold" fill="#D84315" letter-spacing="1">PAGE 1 • {title}</text>
      <text x="56" y="530" font-family="Arial, sans-serif" font-size="16" font-weight="bold" fill="#1E293B">Captain Comet soared high above Metropolis, bright and bold.</text>
      <text x="56" y="554" font-family="Arial, sans-serif" font-size="14" fill="#475569">With his red cape fluttering in the golden sunrise, he watched over the city.</text>
    </svg>"""

    out_png = os.path.join(OUT_DIR, filename)
    png_bytes = resvg_py.svg_to_bytes(svg)
    with open(out_png, "wb") as f:
        f.write(png_bytes)
    print(f"  [OK] Created {filename} ({len(png_bytes)} bytes)")
    return out_png


def build_magical_garden_scene(inner_char_svg: str = "", filename: str = "scene_magical_garden.png") -> str:
    """Magical Garden vector composition with bioluminescent mushrooms, lantern glow, and stars."""
    char_block = ""
    if inner_char_svg:
        char_block = f"""
        <!-- Embedded DiceBear Vector Character -->
        <g transform="translate(235, 220) scale(0.30)">
            {inner_char_svg}
        </g>
        <!-- Golden Acorn Lantern held by character -->
        <g transform="translate(265, 305)">
            <circle cx="85" cy="85" r="75" fill="url(#lanternLight)" />
            <line x1="45" y1="70" x2="85" y2="85" stroke="#F5D0A9" stroke-width="6" stroke-linecap="round" />
            <path d="M 75 80 C 75 70 95 70 95 80 C 95 98 75 98 75 80 Z" fill="#FFA000" stroke="#795548" stroke-width="2" />
            <path d="M 78 73 Q 85 68 92 73" stroke="#4E342E" stroke-width="3" fill="none" />
        </g>
        """
    else:
        # Default stylized Leo character
        char_block = """
        <g transform="translate(255, 300)">
            <circle cx="110" cy="140" r="85" fill="url(#lanternLight)" />
            <circle cx="50" cy="50" r="38" fill="#F5D0A9" />
            <circle cx="50" cy="30" r="42" fill="#5D4037" />
            <circle cx="20" cy="45" r="14" fill="#5D4037" />
            <circle cx="80" cy="45" r="14" fill="#5D4037" />
            <circle cx="38" cy="48" r="4" fill="#3E2723" />
            <circle cx="62" cy="48" r="4" fill="#3E2723" />
            <path d="M 42 64 Q 50 72 58 64" stroke="#C2185B" stroke-width="2.5" fill="none" stroke-linecap="round" />
            <rect x="22" y="85" width="56" height="50" fill="#F5F2EB" rx="6" />
            <rect x="26" y="105" width="48" height="60" fill="#2C4D75" rx="4" />
            <rect x="32" y="85" width="8" height="30" fill="#2C4D75" />
            <rect x="60" y="85" width="8" height="30" fill="#2C4D75" />
            <ellipse cx="36" cy="170" rx="12" ry="6" fill="#8D6E63" />
            <ellipse cx="64" cy="170" rx="12" ry="6" fill="#8D6E63" />
            <line x1="78" y1="110" x2="110" y2="130" stroke="#F5D0A9" stroke-width="7" stroke-linecap="round" />
            <path d="M 100 130 C 100 120 120 120 120 130 C 120 148 100 148 100 130 Z" fill="#FFA000" stroke="#795548" stroke-width="2" />
            <path d="M 103 123 Q 110 118 117 123" stroke="#4E342E" stroke-width="3" fill="none" />
        </g>
        """

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="612" height="612" viewBox="0 0 612 612">
      <defs>
        <linearGradient id="twilightGrad" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stop-color="#0B132B" />
          <stop offset="60%" stop-color="#1C2541" />
          <stop offset="100%" stop-color="#3A506B" />
        </linearGradient>
        <linearGradient id="grassGrad" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stop-color="#48BB78" />
          <stop offset="100%" stop-color="#22543D" />
        </linearGradient>
        <radialGradient id="shroomGlow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stop-color="#FF6B6B" stop-opacity="1" />
          <stop offset="70%" stop-color="#EE5253" stop-opacity="0.9" />
          <stop offset="100%" stop-color="#1C2541" stop-opacity="0" />
        </radialGradient>
        <radialGradient id="lanternLight" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stop-color="#FFF9C4" stop-opacity="1" />
          <stop offset="40%" stop-color="#FFD54F" stop-opacity="0.75" />
          <stop offset="100%" stop-color="#FFA000" stop-opacity="0" />
        </radialGradient>
      </defs>

      <!-- Twilight Sky -->
      <rect width="612" height="612" rx="20" fill="url(#twilightGrad)" />

      <!-- Glowing Stars -->
      <g fill="#FFF">
        <circle cx="80" cy="90" r="2" opacity="0.8" />
        <circle cx="160" cy="60" r="1.5" opacity="0.9" />
        <circle cx="280" cy="110" r="2.5" opacity="0.95" />
        <circle cx="420" cy="70" r="2" opacity="0.8" />
        <circle cx="520" cy="130" r="1.5" opacity="0.75" />
        <circle cx="360" cy="45" r="2" opacity="0.85" />
      </g>

      <!-- Crescent Moon -->
      <circle cx="490" cy="100" r="45" fill="#FFE082" opacity="0.25" />
      <circle cx="490" cy="100" r="32" fill="#FFF9C4" />
      <circle cx="502" cy="94" r="28" fill="#141E34" />

      <!-- Rolling Green Hills -->
      <path d="M -20 380 Q 160 300 340 370 Q 480 420 630 360 L 630 612 L -20 612 Z" fill="#2D3748" opacity="0.6" />
      <path d="M -20 420 Q 180 370 380 430 Q 520 460 630 410 L 630 612 L -20 612 Z" fill="url(#grassGrad)" />

      <!-- Giant Bioluminescent Mushrooms -->
      <ellipse cx="110" cy="440" r="100" fill="url(#shroomGlow)" opacity="0.35" />
      <rect x="95" y="440" width="30" height="90" fill="#E2E8F0" rx="8" />
      <path d="M 50 440 Q 110 360 170 440 Z" fill="#E53E3E" />
      <circle cx="85" cy="410" r="9" fill="#FFF" opacity="0.9" />
      <circle cx="135" cy="415" r="7" fill="#FFF" opacity="0.9" />
      <circle cx="110" cy="385" r="8" fill="#FFF" opacity="0.9" />

      <rect x="495" y="420" width="26" height="110" fill="#E2E8F0" rx="6" />
      <path d="M 450 420 Q 508 345 566 420 Z" fill="#3182CE" />
      <circle cx="485" cy="390" r="8" fill="#FFF" opacity="0.9" />
      <circle cx="530" cy="395" r="7" fill="#FFF" opacity="0.9" />
      <circle cx="508" cy="365" r="8" fill="#FFF" opacity="0.9" />

      <!-- Character -->
      {char_block}

      <!-- Dancing Fireflies -->
      <g fill="#FFF59D">
        <circle cx="210" cy="350" r="3" opacity="0.9" />
        <circle cx="240" cy="270" r="2.5" opacity="0.85" />
        <circle cx="390" cy="310" r="3.5" opacity="0.95" />
        <circle cx="430" cy="250" r="2" opacity="0.8" />
        <circle cx="170" cy="400" r="2.5" opacity="0.9" />
      </g>

      <!-- Storybook Card Overlay -->
      <rect x="36" y="475" width="540" height="100" rx="14" fill="#FFFFFF" opacity="0.94" stroke="#E2E8F0" stroke-width="1.5" />
      <text x="56" y="504" font-family="Arial, sans-serif" font-size="13" font-weight="bold" fill="#2E7D32" letter-spacing="1">PAGE 3 • THE GLOWING WONDER</text>
      <text x="56" y="530" font-family="Arial, sans-serif" font-size="16" font-weight="bold" fill="#1E293B">The ancient gate clicked open into a breathtaking wonderland!</text>
      <text x="56" y="554" font-family="Arial, sans-serif" font-size="14" fill="#475569">Giant glowing mushrooms lit the mossy path as tiny golden fireflies danced.</text>
    </svg>"""

    out_png = os.path.join(OUT_DIR, filename)
    png_bytes = resvg_py.svg_to_bytes(svg)
    with open(out_png, "wb") as f:
        f.write(png_bytes)
    print(f"  [OK] Created {filename} ({len(png_bytes)} bytes)")
    return out_png


# ===========================================================================
# 3. Smooth 2D Vector Animations (Animated WebP & GIF + Keyframes)
# ===========================================================================
def build_vector_animations(inner_char_svg: str = "", prefix: str = "superman") -> dict[str, str]:
    print(f"--- [Method 4] Generating Smooth 2D Vector Animations ({prefix}) ---")
    frames = []
    total_frames = 24

    char_block_template = ""
    if inner_char_svg:
        char_block_template = f"""
        <g transform="translate(205, {{y}}) scale(0.40)">
            {inner_char_svg}
        </g>
        """
    else:
        char_block_template = """
        <g transform="translate(245, {y})">
            <circle cx="60" cy="60" r="42" fill="#FCE0C9" />
            <path d="M 18 55 Q 10 20 50 15 Q 90 10 102 45 Q 105 70 95 75 Q 85 45 70 40 Q 40 40 25 70 Z" fill="#263238" />
            <circle cx="45" cy="58" r="5" fill="#37474F" />
            <circle cx="75" cy="58" r="5" fill="#37474F" />
            <circle cx="47" cy="56" r="1.5" fill="#FFFFFF" />
            <circle cx="77" cy="56" r="1.5" fill="#FFFFFF" />
            <path d="M 50 74 Q 60 84 70 74" stroke="#D84315" stroke-width="3" fill="none" stroke-linecap="round" />
            <path d="M 30 100 L 90 100 L 80 180 L 40 180 Z" fill="#1565C0" />
            <polygon points="60,110 75,125 60,145 45,125" fill="#FFD600" />
            <text x="60" y="132" font-family="Arial, sans-serif" font-size="14" font-weight="bold" fill="#D50000" text-anchor="middle">S</text>
        </g>
        """

    keyframe_paths = {}

    for frame_idx in range(total_frames):
        t = frame_idx / total_frames
        hover_y = math.sin(t * 2 * math.pi) * 16.0
        cloud_x1 = (140 + t * 120) % 700 - 50
        cloud_x2 = (480 + t * 90) % 700 - 50
        cape_ctrl_x = 150 + math.sin(t * 4 * math.pi) * 18.0
        cape_ctrl_y = 290 + math.cos(t * 4 * math.pi) * 12.0
        sun_r = 125 + math.sin(t * 2 * math.pi) * 6.0

        char_block = char_block_template.format(y=170 + hover_y)

        svg_frame = f"""<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 612 612">
          <defs>
            <linearGradient id="skyGrad" x1="0%" y1="0%" x2="0%" y2="100%">
              <stop offset="0%" stop-color="#1A2A6C" />
              <stop offset="50%" stop-color="#B21F1F" />
              <stop offset="100%" stop-color="#FDBB2D" />
            </linearGradient>
            <linearGradient id="bldg1" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stop-color="#141E30" />
              <stop offset="100%" stop-color="#243B55" />
            </linearGradient>
            <linearGradient id="capeGrad" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stop-color="#FF1744" />
              <stop offset="100%" stop-color="#B71C1C" />
            </linearGradient>
          </defs>

          <!-- Sky & Sun -->
          <rect width="612" height="612" fill="url(#skyGrad)" />
          <circle cx="306" cy="430" r="{sun_r}" fill="#FFE082" opacity="0.6" />

          <!-- Skyline -->
          <rect x="40" y="320" width="60" height="200" fill="#111A2E" opacity="0.6" />
          <rect x="130" y="340" width="70" height="180" fill="#111A2E" opacity="0.6" />
          <rect x="430" y="300" width="80" height="220" fill="#111A2E" opacity="0.6" />
          <rect x="10" y="380" width="100" height="232" fill="url(#bldg1)" />
          <rect x="470" y="360" width="120" height="252" fill="url(#bldg1)" />

          <!-- Drifting Clouds -->
          <ellipse cx="{cloud_x1}" cy="170" rx="85" ry="22" fill="#FFFFFF" opacity="0.35" />
          <ellipse cx="{cloud_x2}" cy="130" rx="75" ry="20" fill="#FFFFFF" opacity="0.3" />

          <!-- Fluttering Cape -->
          <path d="M 235 {250 + hover_y} Q {cape_ctrl_x} {cape_ctrl_y} 125 {380 + hover_y * 0.5} Q 210 {350 + hover_y} 275 {290 + hover_y} Z" fill="url(#capeGrad)" opacity="0.95" />

          <!-- Hero Hovering Group -->
          {char_block}

          <!-- Speed Trails -->
          <path d="M {90 - t * 20} {270 + hover_y} Q 220 260 250 250" stroke="#FFF" stroke-width="2.5" stroke-dasharray="10,6" opacity="0.5" fill="none" />
        </svg>"""

        png_bytes = resvg_py.svg_to_bytes(svg_frame)
        frame_img = Image.open(io.BytesIO(png_bytes)).convert("RGB")
        frames.append(frame_img)

        # Save keyframes for visual verification in IDE
        if frame_idx in (0, 6, 12, 18):
            kf_name = f"{prefix}_frame_{frame_idx}.png"
            kf_path = os.path.join(OUT_DIR, kf_name)
            frame_img.save(kf_path)
            keyframe_paths[kf_name] = kf_path

    gif_path = os.path.join(OUT_DIR, f"{prefix}_flying_animation.gif")
    webp_path = os.path.join(OUT_DIR, f"{prefix}_flying_animation.webp")

    frames[0].save(gif_path, save_all=True, append_images=frames[1:], duration=45, loop=0)
    frames[0].save(webp_path, save_all=True, append_images=frames[1:], duration=45, loop=0)

    print(f"  [OK] Created animated GIF: {gif_path} ({os.path.getsize(gif_path)} bytes)")
    print(f"  [OK] Created animated WebP: {webp_path} ({os.path.getsize(webp_path)} bytes)")
    return {"gif": gif_path, "webp": webp_path, **keyframe_paths}


# ===========================================================================
# 4. Interactive HTML Viewer Generation
# ===========================================================================
def build_html_viewer():
    html_content = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Storybook Visual Methods Showcase</title>
  <style>
    :root {
      --bg: #0B0F19;
      --card-bg: rgba(22, 30, 49, 0.75);
      --border: rgba(255, 255, 255, 0.1);
      --accent: #38BDF8;
      --accent-grad: linear-gradient(135deg, #38BDF8, #818CF8);
      --text: #F1F5F9;
      --text-muted: #94A3B8;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      background-color: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      padding: 40px 24px;
      line-height: 1.6;
    }
    .header {
      text-align: center;
      max-width: 900px;
      margin: 0 auto 50px;
    }
    .header h1 {
      font-size: 2.5rem;
      font-weight: 800;
      background: var(--accent-grad);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      margin-bottom: 12px;
    }
    .header p {
      color: var(--text-muted);
      font-size: 1.15rem;
    }
    .section-title {
      font-size: 1.6rem;
      margin: 40px 0 20px;
      padding-bottom: 8px;
      border-bottom: 1px solid var(--border);
      color: #E2E8F0;
    }
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
      gap: 24px;
      margin-bottom: 40px;
    }
    .card {
      background: var(--card-bg);
      backdrop-filter: blur(12px);
      border: 1px solid var(--border);
      border-radius: 16px;
      overflow: hidden;
      display: flex;
      flex-direction: column;
      transition: transform 0.2s ease, border-color 0.2s ease;
    }
    .card:hover {
      transform: translateY(-4px);
      border-color: rgba(56, 189, 248, 0.4);
    }
    .card-media {
      background: #060911;
      display: flex;
      align-items: center;
      justify-content: center;
      aspect-ratio: 1;
      padding: 16px;
    }
    .card-media img {
      max-width: 100%;
      max-height: 100%;
      object-fit: contain;
      border-radius: 8px;
    }
    .card-info {
      padding: 20px;
      flex: 1;
      display: flex;
      flex-direction: column;
    }
    .badge {
      display: inline-block;
      padding: 3px 8px;
      font-size: 0.75rem;
      font-weight: 700;
      letter-spacing: 0.5px;
      text-transform: uppercase;
      border-radius: 6px;
      margin-bottom: 8px;
      width: fit-content;
    }
    .badge-vector { background: rgba(56, 189, 248, 0.15); color: #38BDF8; }
    .badge-scene { background: rgba(52, 211, 153, 0.15); color: #34D399; }
    .badge-anim { background: rgba(244, 114, 182, 0.15); color: #F472B6; }
    .badge-hybrid { background: rgba(251, 191, 36, 0.15); color: #FBBF24; }
    .card-title {
      font-size: 1.15rem;
      font-weight: 700;
      margin-bottom: 6px;
    }
    .card-desc {
      font-size: 0.9rem;
      color: var(--text-muted);
      flex: 1;
    }
  </style>
</head>
<body>
  <div class="header">
    <h1>All Visual Generation Methods Showcase</h1>
    <p>100% Free, Open-Source Vector Characters, Procedural Atmospheric Scenes, Smooth 2D Animations & Combined Pipeline</p>
  </div>

  <!-- METHOD 1: DICEBEAR AVATARS -->
  <h2 class="section-title">Method 1: Open-Source Vector Character Archetypes (DiceBear)</h2>
  <div class="grid">
    <div class="card">
      <div class="card-media"><img src="generated_samples/adventurer_hero.png" alt="Adventurer"></div>
      <div class="card-info">
        <span class="badge badge-vector">DiceBear Adventurer</span>
        <div class="card-title">Captain Comet</div>
        <p class="card-desc">Expressive vector hero archetype with crisp lines, customizable hair, skin tone, and expressions.</p>
      </div>
    </div>
    <div class="card">
      <div class="card-media"><img src="generated_samples/lorelei_hero.png" alt="Lorelei"></div>
      <div class="card-info">
        <span class="badge badge-vector">DiceBear Lorelei</span>
        <div class="card-title">Super Sammy / Explorer</div>
        <p class="card-desc">Modern storybook character with stylized hair and gentle facial features.</p>
      </div>
    </div>
    <div class="card">
      <div class="card-media"><img src="generated_samples/bottts_robot.png" alt="Bottts"></div>
      <div class="card-info">
        <span class="badge badge-vector">DiceBear Bottts</span>
        <div class="card-title">Gizmo Spark (Robot)</div>
        <p class="card-desc">Playful robot with modular antennas, chassis colors, and friendly digital eye sensors.</p>
      </div>
    </div>
    <div class="card">
      <div class="card-media"><img src="generated_samples/avataaars_hero.png" alt="Avataaars"></div>
      <div class="card-info">
        <span class="badge badge-vector">DiceBear Avataaars</span>
        <div class="card-title">Hero Kid</div>
        <p class="card-desc">Clean, universally recognized cartoon avatar with high contrast and friendly styling.</p>
      </div>
    </div>
    <div class="card">
      <div class="card-media"><img src="generated_samples/micah_hero.png" alt="Micah"></div>
      <div class="card-info">
        <span class="badge badge-vector">DiceBear Micah</span>
        <div class="card-title">Leo with Glasses</div>
        <p class="card-desc">Artistic, quirky children's book style with round specs and expressive linework.</p>
      </div>
    </div>
    <div class="card">
      <div class="card-media"><img src="generated_samples/personas_hero.png" alt="Personas"></div>
      <div class="card-info">
        <span class="badge badge-vector">DiceBear Personas</span>
        <div class="card-title">Story Hero</div>
        <p class="card-desc">Minimalist, friendly human persona with soft geometric shapes.</p>
      </div>
    </div>
  </div>

  <!-- METHOD 2: PROCEDURAL VECTOR SCENES -->
  <h2 class="section-title">Method 2: Rich Procedural Vector Scenes (resvg-py)</h2>
  <div class="grid" style="grid-template-columns: repeat(auto-fit, minmax(380px, 1fr));">
    <div class="card">
      <div class="card-media"><img src="generated_samples/scene_metropolis.png" alt="Metropolis Scene"></div>
      <div class="card-info">
        <span class="badge badge-scene">Procedural Vector</span>
        <div class="card-title">Metropolis Sunset Skyline</div>
        <p class="card-desc">Multi-layer skyline with linear twilight gradients, glowing horizon, lit skyscraper windows, drifting clouds, and integrated storybook text card.</p>
      </div>
    </div>
    <div class="card">
      <div class="card-media"><img src="generated_samples/scene_magical_garden.png" alt="Magical Garden Scene"></div>
      <div class="card-info">
        <span class="badge badge-scene">Procedural Vector</span>
        <div class="card-title">Magical Garden at Twilight</div>
        <p class="card-desc">Rolling hills, crescent moon with soft aura, giant glowing bioluminescent mushrooms, golden lantern radial lighting, and dancing fireflies.</p>
      </div>
    </div>
  </div>

  <!-- METHOD 3: COMBINED PIPELINE (ROBUST INTEGRATION) -->
  <h2 class="section-title">Method 3: Combined Robust Pipeline (All Together)</h2>
  <div class="grid" style="grid-template-columns: repeat(auto-fit, minmax(380px, 1fr));">
    <div class="card">
      <div class="card-media"><img src="generated_samples/scene_combined_metropolis_adventurer.png" alt="Combined Metropolis"></div>
      <div class="card-info">
        <span class="badge badge-hybrid">Combined Pipeline</span>
        <div class="card-title">Metropolis + Adventurer Avatar</div>
        <p class="card-desc">DiceBear vector hero embedded seamlessly into the procedural cityscape, wearing a flowing superhero cape with speed trails and story card.</p>
      </div>
    </div>
    <div class="card">
      <div class="card-media"><img src="generated_samples/scene_combined_garden_lorelei.png" alt="Combined Garden"></div>
      <div class="card-info">
        <span class="badge badge-hybrid">Combined Pipeline</span>
        <div class="card-title">Magical Garden + Lorelei Character</div>
        <p class="card-desc">DiceBear character holding the glowing acorn lantern inside the bioluminescent enchanted garden with radial lighting falloff.</p>
      </div>
    </div>
  </div>

  <!-- METHOD 4: SMOOTH 2D ANIMATIONS -->
  <h2 class="section-title">Method 4: Smooth 2D Vector Animations (WebP / GIF)</h2>
  <div class="grid" style="grid-template-columns: repeat(auto-fit, minmax(380px, 1fr));">
    <div class="card">
      <div class="card-media"><img src="generated_samples/superman_flying_animation.gif" alt="Animated Flight"></div>
      <div class="card-info">
        <span class="badge badge-anim">22 FPS Vector Animation</span>
        <div class="card-title">Stylized Superhero Hover & Flight</div>
        <p class="card-desc">24 interpolated SVG keyframes rendered via resvg: sine-wave vertical hover, 4-phase fluttering cape wave, pulsing sun aura, and horizontal cloud drift.</p>
      </div>
    </div>
    <div class="card">
      <div class="card-media"><img src="generated_samples/dicebear_flying_animation.gif" alt="Dicebear Flight"></div>
      <div class="card-info">
        <span class="badge badge-anim">22 FPS Vector Animation</span>
        <div class="card-title">DiceBear Adventurer Flight</div>
        <p class="card-desc">DiceBear vector character animated in flight with fluttering cape, moving skyline background, and drifting sunset clouds.</p>
      </div>
    </div>
  </div>
</body>
</html>
"""
    viewer_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "viewer.html")
    with open(viewer_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"  [OK] Created interactive HTML viewer: {viewer_path}")
    return viewer_path


# ===========================================================================
# Main Execution
# ===========================================================================
def main():
    print("=================================================================")
    print("  RUNNING ALL OPEN-SOURCE GRAPHICS & ANIMATION METHODS")
    print("=================================================================\n")

    # 1. DiceBear Vector Characters
    avatars = generate_dicebear_avatars()

    # Extract inner SVG data for embedding
    adventurer_svg = extract_svg_content(avatars.get("adventurer_hero", ("", "", ""))[2])
    lorelei_svg = extract_svg_content(avatars.get("lorelei_hero", ("", "", ""))[2])

    print("\n--- [Method 2] Procedural Vector Scenes ---")
    # 2. Procedural Scenes (Standalone)
    build_metropolis_scene(inner_char_svg="", filename="scene_metropolis.png", title="THE MORNING PATROL")
    build_magical_garden_scene(inner_char_svg="", filename="scene_magical_garden.png")

    print("\n--- [Method 3] Combined Robust Pipeline (All Together) ---")
    # 3. Combined Scenes (Character + Procedural Landscape + Lighting)
    build_metropolis_scene(
        inner_char_svg=adventurer_svg,
        filename="scene_combined_metropolis_adventurer.png",
        title="CAPTAIN COMET SOARS",
    )
    build_magical_garden_scene(
        inner_char_svg=lorelei_svg,
        filename="scene_combined_garden_lorelei.png",
    )

    print("\n--- [Method 4] Smooth 2D Vector Animations ---")
    # 4. Smooth 2D Vector Animations (both stylized hero and DiceBear hero)
    build_vector_animations(inner_char_svg="", prefix="superman")
    build_vector_animations(inner_char_svg=adventurer_svg, prefix="dicebear")

    # 5. Interactive HTML Viewer
    build_html_viewer()

    print("\n=================================================================")
    print("  ALL ASSETS & VIEWER SUCCESSFULLY GENERATED!")
    print("  Generated directory: demo_methods/generated_samples/")
    print("  HTML Showcase:       demo_methods/viewer.html")
    print("=================================================================")


if __name__ == "__main__":
    main()
