#!/usr/bin/env python3
"""Generate LineageOS-style Droidian Recovery logo_image.png (768x341 xxhdpi)."""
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


def load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont:
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_droidian_emblem(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, accent: tuple[int, int, int]) -> None:
    """Draw a crisp LineageOS-inspired Droidian emblem (outer ring + Debian-style spiral)."""
    # Subtle outer ring in LineageOS Teal (#167C80)
    draw.ellipse(
        [cx - r, cy - r, cx + r, cy + r],
        outline=accent,
        width=10,
    )
    # Inner dark disc
    ir = r - 12
    draw.ellipse(
        [cx - ir, cy - ir, cx + ir, cy + ir],
        fill=(14, 18, 22),
    )

    # Smooth Archimedean spiral (Debian/Droidian swirl) in crimson (#D70A53)
    swirl_color = (0xD7, 0x0A, 0x53)
    pts = []
    steps = 180
    for i in range(steps):
        t = i / (steps - 1)
        angle = 0.4 + t * 3.1 * math.pi
        rad = (0.12 + 0.66 * (1.0 - t * 0.85)) * ir
        # Tapered spiral from outer arc inward
        rad = (0.72 * (1.0 - 0.78 * t)) * ir
        x = cx + rad * math.cos(angle)
        y = cy + rad * math.sin(angle)
        pts.append((x, y))

    for i in range(len(pts) - 1):
        t = i / (len(pts) - 1)
        w = max(4, int(18 * (1.0 - 0.55 * t)))
        draw.line([pts[i], pts[i + 1]], fill=swirl_color, width=w)
        r_dot = w // 2
        draw.ellipse(
            [pts[i][0] - r_dot, pts[i][1] - r_dot, pts[i][0] + r_dot, pts[i][1] + r_dot],
            fill=swirl_color,
        )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", help="Output PNG path")
    ap.add_argument("--width", type=int, default=768)
    ap.add_argument("--height", type=int, default=341)
    args = ap.parse_args()

    # Render at 2x supersampling for crisp anti-aliasing, then downsample with LANCZOS
    scale = 2
    w, h = args.width * scale, args.height * scale
    img = Image.new("RGB", (w, h), (0, 0, 0))
    draw = ImageDraw.Draw(img)

    title_font = load_font(FONT_CANDIDATES_LIGHT, 84 * scale)
    sub_font = load_font(FONT_CANDIDATES_REGULAR, 72 * scale)

    # Left-aligned "Droidian" / "Recovery" text matching LineageOS/UBports layout
    draw.text((28 * scale, 48 * scale), "Droidian", font=title_font, fill=(245, 245, 245))
    draw.text((28 * scale, 168 * scale), "Recovery", font=sub_font, fill=(22, 124, 128))

    # Right-side emblem
    draw_droidian_emblem(draw, cx=620 * scale, cy=170 * scale, r=104 * scale, accent=(22, 124, 128))

    out_img = img.resize((args.width, args.height), Image.Resampling.LANCZOS)
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    out_img.save(args.output, "PNG", optimize=True)
    print(f"Generated {args.output} ({args.width}x{args.height})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
