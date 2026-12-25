#!/usr/bin/env python3
"""Generate LineageOS-style Droidian Recovery branding and high-DPI minui fonts."""
import argparse
import math
import os
from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES_LIGHT = [
    "/usr/share/fonts/noto/NotoSans-Light.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Light.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-ExtraLight.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
]

FONT_CANDIDATES_REGULAR = [
    "/usr/share/fonts/noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]

MONO_REGULAR = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
]

MONO_BOLD = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf",
]


def load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont:
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_droidian_emblem(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, accent: tuple[int, int, int]) -> None:
    """Draw a crisp LineageOS-inspired Droidian emblem (outer ring + Debian-style spiral)."""
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=accent, width=10)
    ir = r - 12
    draw.ellipse([cx - ir, cy - ir, cx + ir, cy + ir], fill=(14, 18, 22))

    swirl_color = (0xD7, 0x0A, 0x53)
    pts = []
    steps = 180
    for i in range(steps):
        t = i / (steps - 1)
        angle = 0.4 + t * 3.1 * math.pi
        rad = (0.72 * (1.0 - 0.78 * t)) * ir
        pts.append((cx + rad * math.cos(angle), cy + rad * math.sin(angle)))

    for i in range(len(pts) - 1):
        t = i / (len(pts) - 1)
        w = max(4, int(18 * (1.0 - 0.55 * t)))
        draw.line([pts[i], pts[i + 1]], fill=swirl_color, width=w)
        r_dot = w // 2
        draw.ellipse(
            [pts[i][0] - r_dot, pts[i][1] - r_dot, pts[i][0] + r_dot, pts[i][1] + r_dot],
            fill=swirl_color,
        )


def generate_logo(output: str, width: int = 900, height: int = 400) -> None:
    scale = 2
    w, h = width * scale, height * scale
    img = Image.new("RGB", (w, h), (0, 0, 0))
    draw = ImageDraw.Draw(img)

    title_font = load_font(FONT_CANDIDATES_LIGHT, int(98 * scale))
    sub_font = load_font(FONT_CANDIDATES_REGULAR, int(84 * scale))

    draw.text((32 * scale, 56 * scale), "Droidian", font=title_font, fill=(245, 245, 245))
    draw.text((32 * scale, 196 * scale), "Recovery", font=sub_font, fill=(22, 124, 128))

    draw_droidian_emblem(draw, cx=725 * scale, cy=200 * scale, r=122 * scale, accent=(22, 124, 128))

    out_img = img.resize((width, height), Image.Resampling.LANCZOS)
    os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
    out_img.save(output, "PNG", optimize=True)
    print(f"Generated {output} ({width}x{height})")


def generate_minui_font(output: str, char_w: int, char_h: int) -> None:
    """Generate a 96x2 grayscale ('L') ASCII bitmap font for minui."""
    cols = 96
    img = Image.new("L", (cols * char_w, 2 * char_h), 0)
    draw = ImageDraw.Draw(img)

    # Size monospace font to fit cleanly inside char_w x char_h
    font_size = max(12, int(char_h * 0.72))
    reg_font = load_font(MONO_REGULAR, font_size)
    bold_font = load_font(MONO_BOLD, font_size)

    for row, font in enumerate([reg_font, bold_font]):
        y_base = row * char_h
        for i in range(cols):
            ch = chr(0x20 + i)
            x_base = i * char_w
            bbox = draw.textbbox((0, 0), ch, font=font)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
            tx = x_base + (char_w - tw) // 2 - bbox[0]
            ty = y_base + int((char_h - th) * 0.45) - bbox[1]
            draw.text((tx, ty), ch, font=font, fill=255)

    os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
    img.save(output, "PNG", optimize=True)
    print(f"Generated {output} ({cols * char_w}x{2 * char_h}, cell {char_w}x{char_h})")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("res_images_dir", help="Output res/images directory")
    args = ap.parse_args()

    generate_logo(os.path.join(args.res_images_dir, "logo_image.png"), width=900, height=400)
    generate_minui_font(os.path.join(args.res_images_dir, "font.png"), char_w=26, char_h=46)
    generate_minui_font(os.path.join(args.res_images_dir, "font_menu.png"), char_w=34, char_h=60)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
