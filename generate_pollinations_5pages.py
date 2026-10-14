"""Generate 5 sequential storybook pages using Pollinations AI ONLY to evaluate character consistency."""

from __future__ import annotations

import io
import os
import sys
import time
import urllib.parse
import urllib.request
from PIL import Image, ImageDraw, ImageFont

OUTPUT_DIR = "output/pollinations_test"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# 1. Verbatim Locked Character Blueprint (consistent across all 5 prompts)
CHARACTER_LOCK = (
    "Children's book watercolor illustration of Leo, a 6-year-old young boy with tousled wavy chestnut-brown curls, "
    "wide sparkling hazel eyes, friendly smile, wearing a cozy moss-green knit sweater, roll-cuff indigo denim overalls, "
    "bright yellow rain boots, and holding a glowing brass acorn-lantern tied with a red cord. "
)

STYLE_LOCK = (
    "Whimsical children's picture book style, warm watercolor and gouache textures, "
    "vibrant harmonious colors, clean friendly shapes, no text, no words, no watermarks."
)

PAGES = [
    {
        "page": 1,
        "title": "The Sunny Meadow",
        "scene": "Leo standing happily in a sunny rolling meadow with yellow dandelions and wildflowers, a quaint cottage roof on the distant hill, clear bright morning sky.",
    },
    {
        "page": 2,
        "title": "The Mossy Gate",
        "scene": "Leo reaching out with curious eyes beside an ancient stone wall draped with green ivy, discovering an ornate wrought-iron garden gate with a glowing golden keyhole.",
    },
    {
        "page": 3,
        "title": "The Magical Garden",
        "scene": "Leo smiling with wonder inside an enchanted secret garden with giant glowing mushrooms, winding cobblestone path, and dancing golden fireflies.",
    },
    {
        "page": 4,
        "title": "A Brave Step Forward",
        "scene": "Leo balancing carefully across smooth river stepping stones in a sparkling stream, holding his glowing lantern to gently rescue a glowing crystal flower blossom.",
    },
    {
        "page": 5,
        "title": "The Warm Journey Home",
        "scene": "Leo sitting peacefully on a mossy wooden bench beneath blooming twilight tree branches, looking out at the warm golden peach sunset with a proud gentle smile.",
    },
]


def fetch_image(prompt: str, seed: int = 42, timeout: int = 45) -> Image.Image:
    """Fetch an image from Pollinations turbo endpoint."""
    clean_prompt = " ".join(prompt.split()).strip()
    if len(clean_prompt) > 1000:
        clean_prompt = clean_prompt[:990].rsplit(" ", 1)[0]

    encoded = urllib.parse.quote(clean_prompt)
    url = (
        f"https://image.pollinations.ai/prompt/{encoded}"
        f"?width=512&height=512&seed={seed}&model=turbo&nologo=true&enhance=false"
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
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        img = Image.open(io.BytesIO(resp.read())).convert("RGB")
        w, h = img.size
        return img.crop((0, 0, w, h - 34)).resize((w, h), Image.Resampling.LANCZOS)


def build_montage_grid(image_paths: list[str], output_grid_path: str):
    """Combines all 5 images into a horizontal review strip with page titles."""
    img_size = 400
    gap = 20
    header_h = 130
    card_footer_h = 70
    total_w = gap + (img_size + gap) * len(image_paths)
    total_h = header_h + img_size + card_footer_h + 30

    grid = Image.new("RGB", (total_w, total_h), (248, 245, 240))
    draw = ImageDraw.Draw(grid)

    try:
        font_header = ImageFont.truetype("assets/fonts/ComicNeue-Bold.ttf", 34)
        font_sub = ImageFont.truetype("assets/fonts/ComicNeue-Regular.ttf", 20)
        font_title = ImageFont.truetype("assets/fonts/ComicNeue-Bold.ttf", 20)
        font_page = ImageFont.truetype("assets/fonts/ComicNeue-Regular.ttf", 16)
    except Exception:
        font_header = font_sub = font_title = font_page = None

    # Header Card
    draw.rounded_rectangle([gap, 15, total_w - gap, header_h - 15], radius=14, fill=(255, 255, 255), outline=(225, 215, 200), width=2)
    draw.text((total_w // 2, 42), "POLLINATIONS AI: 5-PAGE CHARACTER CONSISTENCY AUDIT", fill=(30, 40, 55), anchor="mm", font=font_header)
    draw.text(
        (total_w // 2, 85),
        "Protagonist: Leo (Chestnut curls, Green sweater, Indigo overalls, Acorn lantern) across 5 sequential story beats",
        fill=(100, 115, 130),
        anchor="mm",
        font=font_sub,
    )

    for i, (path, page_info) in enumerate(zip(image_paths, PAGES)):
        im = Image.open(path).convert("RGB")
        im_resized = im.resize((img_size, img_size), Image.Resampling.LANCZOS)
        x = gap + i * (img_size + gap)
        y = header_h

        # Card container background
        draw.rounded_rectangle([x - 5, y - 5, x + img_size + 5, y + img_size + card_footer_h + 5], radius=12, fill=(255, 255, 255), outline=(220, 210, 195), width=2)
        grid.paste(im_resized, (x, y))

        # Footer labels
        draw.text((x + img_size // 2, y + img_size + 24), f"PAGE {page_info['page']}: {page_info['title']}", fill=(35, 45, 60), anchor="mm", font=font_title)
        draw.text((x + img_size // 2, y + img_size + 50), "Pollinations Diffusion (Turbo)", fill=(130, 110, 90), anchor="mm", font=font_page)

    grid.save(output_grid_path, "PNG")
    print(f"\n[MONTAGE CREATED] Consistency Grid saved: {output_grid_path}")


def main():
    print("=" * 65)
    print("   GENERATING 5 SEQUENTIAL PAGES WITH POLLINATIONS AI ONLY   ")
    print("      Testing character & art style consistency across beats ")
    print("=" * 65)

    generated_paths = []
    base_seed = 42

    for p in PAGES:
        p_num = p["page"]
        p_title = p["title"]
        p_scene = p["scene"]
        out_path = os.path.join(OUTPUT_DIR, f"page_{p_num}.png")

        full_prompt = f"{CHARACTER_LOCK} {p_scene} {STYLE_LOCK}"
        print(f"\n[Page {p_num}/5]: '{p_title}'")
        print(f"  Requesting from Pollinations (seed={base_seed})...")

        t0 = time.time()
        max_retries = 5
        success = False

        for attempt in range(1, max_retries + 1):
            try:
                img = fetch_image(full_prompt, seed=base_seed, timeout=45)
                img.save(out_path, "PNG")
                elapsed = time.time() - t0
                kb = os.path.getsize(out_path) / 1024
                print(f"  -> SUCCESS! Saved {out_path} ({kb:.1f} KB in {elapsed:.2f}s)")
                generated_paths.append(out_path)
                success = True
                break
            except Exception as e:
                wait_sec = attempt * 4 + 2
                print(f"  -> Attempt {attempt} failed ({e}). Pacing throttle: waiting {wait_sec}s...")
                time.sleep(wait_sec)

        if not success:
            print(f"  -> ERROR: Failed to generate Page {p_num} from Pollinations after {max_retries} attempts.")
            return

        # Pacing delay between sequential requests to respect Pollinations free concurrency limit
        print("  Pacing 5s before next beat...")
        time.sleep(5)

    grid_path = os.path.join(OUTPUT_DIR, "pollinations_5page_consistency_grid.png")
    build_montage_grid(generated_paths, grid_path)

    print("\n" + "=" * 65)
    print("                    AUDIT COMPLETED                           ")
    print("=" * 65)
    for p_path in generated_paths:
        print(f"  Page: {os.path.abspath(p_path)}")
    print(f"  Grid: {os.path.abspath(grid_path)}")
    print("=" * 65)


if __name__ == "__main__":
    main()
