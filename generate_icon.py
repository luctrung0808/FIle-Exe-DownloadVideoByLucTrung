"""Generate modern PNG and multi-size ICO icons for Download video by LucTrung."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw


def _lerp(a: int, b: int, t: float) -> int:
    return int(round(a + (b - a) * t))


def _create_gradient_background(size: int) -> Image.Image:
    """Create a dark charcoal background with a subtle crimson-to-sapphire diagonal accent."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    pixels = img.load()

    # Palette corners: top-left crimson-dark, center deep charcoal, bottom-right deep blue
    tl = (180, 28, 36)
    mid = (22, 23, 30)
    br = (26, 78, 156)

    for y in range(size):
        ny = y / (size - 1)
        for x in range(size):
            nx = x / (size - 1)
            diag = (nx + ny) * 0.5  # 0.0 top-left -> 1.0 bottom-right
            if diag < 0.45:
                t = diag / 0.45
                r = _lerp(tl[0], mid[0], t)
                g = _lerp(tl[1], mid[1], t)
                b = _lerp(tl[2], mid[2], t)
            elif diag > 0.60:
                t = (diag - 0.60) / 0.40
                r = _lerp(mid[0], br[0], t)
                g = _lerp(mid[1], br[1], t)
                b = _lerp(mid[2], br[2], t)
            else:
                r, g, b = mid
            pixels[x, y] = (r, g, b, 255)

    # Apply rounded square alpha mask
    mask = Image.new("L", (size, size), 0)
    mask_draw = ImageDraw.Draw(mask)
    pad = int(size * 0.04)
    radius = int(size * 0.22)
    mask_draw.rounded_rectangle(
        (pad, pad, size - pad - 1, size - pad - 1),
        radius=radius,
        fill=255,
    )
    img.putalpha(mask)

    # Crisp subtle border ring
    overlay = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ov_draw = ImageDraw.Draw(overlay)
    ov_draw.rounded_rectangle(
        (pad + 2, pad + 2, size - pad - 3, size - pad - 3),
        radius=radius - 2,
        outline=(255, 255, 255, 42),
        width=max(2, size // 128),
    )
    return Image.alpha_composite(img, overlay)


def _draw_download_symbol(img: Image.Image) -> Image.Image:
    """Draw a crisp white download arrow and bottom tray bar."""
    size = img.width
    overlay = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    cx = size // 2

    # Soft crimson glow behind arrow
    glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    glow_r = int(size * 0.25)
    glow_draw.ellipse(
        (cx - glow_r, int(size * 0.22), cx + glow_r, int(size * 0.22) + glow_r * 2),
        fill=(229, 57, 53, 55),
    )
    img = Image.alpha_composite(img, glow)

    # Arrow shaft
    shaft_half = int(size * 0.07)
    shaft_top = int(size * 0.21)
    shaft_bottom = int(size * 0.54)
    draw.rounded_rectangle(
        (cx - shaft_half, shaft_top, cx + shaft_half, shaft_bottom),
        radius=int(size * 0.03),
        fill=(255, 255, 255, 255),
    )

    # Arrow head triangle
    head_half = int(size * 0.20)
    head_top = int(size * 0.47)
    head_tip = int(size * 0.67)
    draw.polygon(
        [
            (cx - head_half, head_top),
            (cx + head_half, head_top),
            (cx, head_tip),
        ],
        fill=(255, 255, 255, 255),
    )

    # Bottom tray bar (accented with crisp white + small red highlight pill)
    tray_half = int(size * 0.27)
    tray_top = int(size * 0.73)
    tray_bottom = int(size * 0.79)
    draw.rounded_rectangle(
        (cx - tray_half, tray_top, cx + tray_half, tray_bottom),
        radius=int(size * 0.03),
        fill=(255, 255, 255, 245),
    )

    # Small red accent dot at top-right inside icon badge
    dot_r = int(size * 0.038)
    dot_cx = int(size * 0.77)
    dot_cy = int(size * 0.23)
    draw.ellipse(
        (dot_cx - dot_r, dot_cy - dot_r, dot_cx + dot_r, dot_cy + dot_r),
        fill=(244, 67, 54, 255),
    )

    return Image.alpha_composite(img, overlay)


def generate_icons(output_dir: str | Path = "assets") -> tuple[Path, Path]:
    """Generate assets/app_icon.png (256x256) and multi-size assets/app_icon.ico."""
    assets_dir = Path(output_dir)
    assets_dir.mkdir(parents=True, exist_ok=True)

    master = _draw_download_symbol(_create_gradient_background(512))

    png_path = assets_dir / "app_icon.png"
    png_img = master.resize((256, 256), Image.Resampling.LANCZOS)
    png_img.save(png_path, format="PNG")

    ico_path = assets_dir / "app_icon.ico"
    ico_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    master.save(ico_path, format="ICO", sizes=ico_sizes)

    return png_path, ico_path


if __name__ == "__main__":
    png, ico = generate_icons(Path(__file__).resolve().parent / "assets")
    print(f"Generated: {png}")
    print(f"Generated: {ico}")
