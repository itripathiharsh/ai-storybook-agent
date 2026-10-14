"""Dual Image Generator: Generates images using BOTH Local (Offline) and Pollinations (AI Diffusion).

Usage:
    python generate_both.py
    python generate_both.py "A young brave explorer discovering a magical garden"
    python generate_both.py --prompt "A shy little robot holding a glowing lantern"
"""

from __future__ import annotations

import argparse
import os
import sys
import time
import urllib.parse
import urllib.request
from PIL import Image, ImageDraw, ImageFont

from src.providers.offline import OfflineImageProvider, OfflineLLMProvider
from src.state import CharacterBible


def fetch_pollinations_image(prompt: str, width: int = 512, height: int = 512, seed: int = 42, timeout: int = 40) -> Image.Image:
    """Fetch an AI diffusion image from Pollinations.ai free public endpoint."""
    clean_prompt = " ".join(prompt.split()).strip()
    if len(clean_prompt) > 1000:
        clean_prompt = clean_prompt[:990].rsplit(" ", 1)[0]

    encoded = urllib.parse.quote(clean_prompt)
    url = (
        f"https://image.pollinations.ai/prompt/{encoded}"
        f"?width={width}&height={height}&seed={seed}&model=turbo&nologo=true&enhance=false"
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
        import io
        img = Image.open(io.BytesIO(resp.read())).convert("RGB")
        w, h = img.size
        return img.crop((0, 0, w, h - 34)).resize((w, h), Image.Resampling.LANCZOS)


def create_side_by_side_comparison(
    prompt: str,
    local_img_path: str,
    pollinations_img_path: str,
    output_path: str,
) -> str:
    """Combines both images side-by-side with titles and prompt header."""
    img_local = Image.open(local_img_path).convert("RGB")
    img_polli = Image.open(pollinations_img_path).convert("RGB")

    # Standardize image size for side-by-side comparison (768x768 each)
    target_dim = 768
    img_local = img_local.resize((target_dim, target_dim), Image.Resampling.LANCZOS)
    img_polli = img_polli.resize((target_dim, target_dim), Image.Resampling.LANCZOS)

    canvas_w = target_dim * 2 + 60
    header_h = 160
    footer_h = 70
    canvas_h = header_h + target_dim + footer_h

    canvas = Image.new("RGB", (canvas_w, canvas_h), (248, 245, 240))
    draw = ImageDraw.Draw(canvas)

    # Fonts
    try:
        font_header = ImageFont.truetype("assets/fonts/ComicNeue-Bold.ttf", 36)
        font_sub = ImageFont.truetype("assets/fonts/ComicNeue-Regular.ttf", 22)
        font_badge = ImageFont.truetype("assets/fonts/ComicNeue-Bold.ttf", 24)
    except Exception:
        font_header = font_sub = font_badge = None

    # Top Header Banner
    draw.rounded_rectangle([20, 20, canvas_w - 20, header_h - 20], radius=16, fill=(255, 255, 255), outline=(220, 210, 195), width=2)
    draw.text((canvas_w // 2, 45), "SIDE-BY-SIDE ENGINE COMPARISON", fill=(30, 40, 55), anchor="mm", font=font_header)
    
    # Prompt display (truncated if long)
    disp_prompt = prompt if len(prompt) <= 100 else prompt[:97] + "..."
    draw.text((canvas_w // 2, 95), f'Prompt: "{disp_prompt}"', fill=(90, 105, 120), anchor="mm", font=font_sub)

    # Paste Local Image (Left)
    x_local = 20
    y_img = header_h
    canvas.paste(img_local, (x_local, y_img))
    draw.rectangle([x_local, y_img, x_local + target_dim, y_img + target_dim], outline=(70, 130, 90), width=4)

    # Label Badge for Local
    draw.rounded_rectangle([x_local + 20, y_img + 20, x_local + 340, y_img + 70], radius=10, fill=(35, 95, 55))
    draw.text((x_local + 180, y_img + 45), "LOCAL (Procedural PIL)", fill=(255, 255, 255), anchor="mm", font=font_badge)

    # Paste Pollinations Image (Right)
    x_polli = target_dim + 40
    canvas.paste(img_polli, (x_polli, y_img))
    draw.rectangle([x_polli, y_img, x_polli + target_dim, y_img + target_dim], outline=(180, 100, 40), width=4)

    # Label Badge for Pollinations
    draw.rounded_rectangle([x_polli + 20, y_img + 20, x_polli + 340, y_img + 70], radius=10, fill=(180, 85, 30))
    draw.text((x_polli + 180, y_img + 45), "POLLINATIONS (AI Diffusion)", fill=(255, 255, 255), anchor="mm", font=font_badge)

    # Footer note
    draw.text(
        (canvas_w // 2, canvas_h - 35),
        "Local Engine = 100% Guaranteed Character Consistency | Pollinations = Public Online Generative AI",
        fill=(120, 130, 140),
        anchor="mm",
        font=font_sub,
    )

    canvas.save(output_path, "PNG")
    return output_path


def main():
    parser = argparse.ArgumentParser(description="Generate an image using BOTH Local and Pollinations engines.")
    parser.add_argument("prompt", nargs="?", default="", help="Text prompt for the image")
    parser.add_argument("--prompt", "-p", dest="opt_prompt", default="", help="Text prompt for the image")
    parser.add_argument("--outdir", "-o", default="output/comparison", help="Output directory to save images")
    args = parser.parse_args()

    user_prompt = args.prompt or args.opt_prompt
    if not user_prompt:
        print("\n=======================================================")
        print("         DUAL IMAGE ENGINE GENERATOR                  ")
        print("  Generates using BOTH Local (PIL) and Pollinations AI ")
        print("=======================================================\n")
        try:
            user_prompt = input("Enter your story / character prompt (or press Enter for default):\n> ").strip()
        except EOFError:
            user_prompt = ""

    if not user_prompt:
        user_prompt = "A young brave adventurer named Leo with wavy chestnut hair and cozy green sweater discovering a hidden glowing magical garden"
        print(f"\n[Using Default Prompt]: {user_prompt}\n")
    else:
        print(f"\n[Prompt]: {user_prompt}\n")

    os.makedirs(args.outdir, exist_ok=True)
    local_out_path = os.path.join(args.outdir, "local_image.png")
    pollinations_out_path = os.path.join(args.outdir, "pollinations_image.png")
    comparison_out_path = os.path.join(args.outdir, "comparison_side_by_side.png")

    # -------------------------------------------------------------
    # 1. LOCAL (OFFLINE) GENERATION
    # -------------------------------------------------------------
    print("-" * 60)
    print("1/2 Generating with LOCAL Engine (Deterministic Pillow)...")
    t0 = time.time()
    try:
        offline_provider = OfflineImageProvider(width=1800, height=1800)
        # Parse prompt to ensure character attributes
        llm = OfflineLLMProvider()
        parsed = llm.parse_prompt(user_prompt)
        bible = llm.design_character(parsed)
        
        # Render page illustration
        offline_provider.generate_page_image(
            prompt=user_prompt,
            char_sheet_path="",
            output_path=local_out_path,
            seed=42,
        )
        local_time = time.time() - t0
        local_size_kb = os.path.getsize(local_out_path) / 1024
        print(f"    SUCCESS! Saved: {local_out_path}")
        print(f"    Dimensions: 1800x1800 | Size: {local_size_kb:.1f} KB | Time: {local_time:.2f}s")
    except Exception as e:
        print(f"    LOCAL GENERATION ERROR: {e}")
        return

    # -------------------------------------------------------------
    # 2. POLLINATIONS (ONLINE AI DIFFUSION) GENERATION
    # -------------------------------------------------------------
    print("-" * 60)
    print("2/2 Generating with POLLINATIONS AI (Online Diffusion)...")
    t0 = time.time()
    try:
        diffusion_img = fetch_pollinations_image(user_prompt, width=512, height=512, seed=42, timeout=40)
        diffusion_img.save(pollinations_out_path, "PNG")
        polli_time = time.time() - t0
        polli_size_kb = os.path.getsize(pollinations_out_path) / 1024
        print(f"    SUCCESS! Saved: {pollinations_out_path}")
        print(f"    Dimensions: 512x512 | Size: {polli_size_kb:.1f} KB | Time: {polli_time:.2f}s")
    except Exception as e:
        print(f"    POLLINATIONS ERROR (Network or API issue): {e}")
        print("    Pollinations online request could not complete.")
        return

    # -------------------------------------------------------------
    # 3. COMBINE INTO SIDE-BY-SIDE COMPARISON
    # -------------------------------------------------------------
    print("-" * 60)
    print("Creating Side-by-Side Comparison Image...")
    try:
        create_side_by_side_comparison(
            prompt=user_prompt,
            local_img_path=local_out_path,
            pollinations_img_path=pollinations_out_path,
            output_path=comparison_out_path,
        )
        print(f"    SUCCESS! Side-by-side saved: {comparison_out_path}")
    except Exception as e:
        print(f"    Warning: Could not compose side-by-side: {e}")

    # -------------------------------------------------------------
    # SUMMARY
    # -------------------------------------------------------------
    print("\n" + "=" * 60)
    print("                  GENERATION SUMMARY                        ")
    print("=" * 60)
    print(f"  Prompt:             {user_prompt}")
    print(f"  [1] Local Image:    {os.path.abspath(local_out_path)}")
    print(f"  [2] Pollinations:   {os.path.abspath(pollinations_out_path)}")
    print(f"  [3] Side-by-Side:   {os.path.abspath(comparison_out_path)}")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
