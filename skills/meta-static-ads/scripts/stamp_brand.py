#!/usr/bin/env python3
"""Composite crisp logo, contrast-checked CTA pill, and legal footnote in Pillow.

USAGE:
  python3 stamp_brand.py --in raw.png --out locked.png --format feed-1x1
                         [--brand-profile brand-profile.json]
                         [--logo-image assets/logo.png | --logo-text BRAND]
                         [--cta "GET STARTED"] [--footnote "Terms apply"]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

TARGET_DIMS = {
    "feed-1x1": (1080, 1080),
    "1:1": (1080, 1080),
    "feed-4x5": (1080, 1350),
    "4:5": (1080, 1350),
    "story-9x16": (1080, 1920),
    "9:16": (1080, 1920),
}

COMMON_BOLD_FONTS = (
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
)

COMMON_REGULAR_FONTS = (
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "C:/Windows/Fonts/arial.ttf",
)


def parse_hex(hex_str: str, fallback: tuple[int, int, int] = (17, 17, 17)) -> tuple[int, int, int]:
    cleaned = hex_str.strip().lstrip("#")
    if len(cleaned) != 6:
        return fallback
    try:
        return (int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16))
    except ValueError:
        return fallback


def relative_luminance(rgb: tuple[int, int, int]) -> float:
    def channel(c: int) -> float:
        srgb = c / 255.0
        return srgb / 12.92 if srgb <= 0.03928 else ((srgb + 0.055) / 1.055) ** 2.4

    r, g, b = rgb
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def pick_wcag_ink(bg_rgb: tuple[int, int, int]) -> tuple[int, int, int]:
    bg_l = relative_luminance(bg_rgb)
    dark_contrast = (bg_l + 0.05) / (relative_luminance((17, 17, 17)) + 0.05)
    light_contrast = (relative_luminance((255, 255, 255)) + 0.05) / (bg_l + 0.05)
    return (17, 17, 17) if dark_contrast >= light_contrast else (255, 255, 255)


def resolve_font(explicit_path: str | None, size: int, bold: bool = True) -> ImageFont.ImageFont:
    candidates = ([explicit_path] if explicit_path else []) + list(
        COMMON_BOLD_FONTS if bold else COMMON_REGULAR_FONTS
    )
    for path in candidates:
        if path and Path(path).is_file():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def extract_profile_defaults(profile_path: Path | None) -> dict[str, object]:
    if not profile_path or not profile_path.is_file():
        return {}
    data = json.loads(profile_path.read_text(encoding="utf-8"))
    accent = ""
    for swatch in data.get("palette", []):
        if isinstance(swatch, dict) and str(swatch.get("role", "")).lower() == "accent":
            accent = str(swatch.get("hex", ""))
            break
    fonts = data.get("fonts", {}) if isinstance(data.get("fonts"), dict) else {}
    logo = data.get("logo", {}) if isinstance(data.get("logo"), dict) else {}
    legal = data.get("legal", {}) if isinstance(data.get("legal"), dict) else {}
    return {
        "accent": accent,
        "font_bold": str(fonts.get("display_path") or fonts.get("grotesk_bold_path") or ""),
        "font_regular": str(fonts.get("body_path") or ""),
        "logo_image": str(logo.get("image_path") or ""),
        "logo_text": str(logo.get("fallback_text") or data.get("brand_name") or ""),
        "footnote": str(legal.get("disclaimer_line") or ""),
        "base_dir": profile_path.parent,
    }


def apply_brand_stamp(
    src: Path,
    dest: Path,
    fmt: str,
    *,
    profile_path: Path | None = None,
    logo_image: Path | None = None,
    logo_text: str = "",
    cta_text: str = "",
    footnote: str = "",
    accent_hex: str = "",
    font_path: Path | None = None,
) -> dict[str, object]:
    if fmt not in TARGET_DIMS:
        raise ValueError(f"unsupported format '{fmt}'; choose one of {sorted(TARGET_DIMS)}")

    defaults = extract_profile_defaults(profile_path)
    base_dir = defaults.get("base_dir", src.parent)
    w, h = TARGET_DIMS[fmt]
    safe_bottom = 220 if fmt in ("story-9x16", "9:16") else int(h * 0.15)
    safe_top = 220 if fmt in ("story-9x16", "9:16") else 64
    margin_x = 72

    resolved_accent = accent_hex or str(defaults.get("accent") or "#111111")
    accent_rgb = parse_hex(resolved_accent, (17, 17, 17))
    cta_ink = pick_wcag_ink(accent_rgb)

    if not logo_image and defaults.get("logo_image"):
        candidate = Path(str(defaults["logo_image"]))
        if not candidate.is_absolute() and isinstance(base_dir, Path):
            candidate = base_dir / candidate
        if candidate.is_file():
            logo_image = candidate
    resolved_logo_text = logo_text or str(defaults.get("logo_text") or "")
    resolved_footnote = footnote or str(defaults.get("footnote") or "")
    bold_font = resolve_font(
        str(font_path) if font_path else str(defaults.get("font_bold") or ""),
        size=30,
        bold=True,
    )
    small_font = resolve_font(
        str(font_path) if font_path else str(defaults.get("font_regular") or ""),
        size=22,
        bold=False,
    )

    with Image.open(src) as raw:
        canvas = ImageOps.fit(raw.convert("RGBA"), (w, h), method=Image.Resampling.LANCZOS)

    draw = ImageDraw.Draw(canvas)

    # Top-left logo composite or fallback wordmark
    if logo_image and logo_image.is_file():
        with Image.open(logo_image) as raw_logo:
            logo_rgba = raw_logo.convert("RGBA")
            logo_rgba.thumbnail((240, 84), Image.Resampling.LANCZOS)
            canvas.alpha_composite(logo_rgba, (margin_x, safe_top))
    elif resolved_logo_text:
        bbox = draw.textbbox((0, 0), resolved_logo_text, font=bold_font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        text_y = safe_top
        draw.text((margin_x, text_y), resolved_logo_text, font=bold_font, fill=(255, 255, 255, 240))
        draw.rectangle(
            [margin_x, text_y + th + 10, margin_x + min(tw, 220), text_y + th + 15],
            fill=accent_rgb + (255,),
        )

    # Optional muted footnote placed cleanly right above safe bottom line
    cta_bottom_anchor = h - safe_bottom - 24
    if resolved_footnote:
        fbox = draw.textbbox((0, 0), resolved_footnote, font=small_font)
        fh = fbox[3] - fbox[1]
        fy = h - safe_bottom - fh - 10
        draw.text((margin_x, fy), resolved_footnote, font=small_font, fill=(235, 235, 235, 215))
        cta_bottom_anchor = fy - 18

    # High-contrast CTA pill
    if cta_text:
        cbox = draw.textbbox((0, 0), cta_text, font=bold_font)
        tw, th = cbox[2] - cbox[0], cbox[3] - cbox[1]
        pad_x, pad_y = 32, 18
        pill_w = tw + pad_x * 2
        pill_h = th + pad_y * 2
        x0 = margin_x
        y1 = cta_bottom_anchor
        y0 = y1 - pill_h
        x1 = x0 + pill_w
        draw.rounded_rectangle([x0, y0, x1, y1], radius=pill_h // 2, fill=accent_rgb + (255,))
        tx = x0 + (pill_w - tw) // 2 - cbox[0]
        ty = y0 + (pill_h - th) // 2 - cbox[1]
        draw.text((tx, ty), cta_text, font=bold_font, fill=cta_ink + (255,))

    dest.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(dest, format="PNG", optimize=True)
    return {
        "out": str(dest),
        "dimensions": f"{w}x{h}",
        "accent": resolved_accent,
        "cta_ink": f"#{cta_ink[0]:02x}{cta_ink[1]:02x}{cta_ink[2]:02x}",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="src", required=True, type=Path)
    parser.add_argument("--out", dest="dest", required=True, type=Path)
    parser.add_argument("--format", dest="fmt", default="feed-1x1", choices=sorted(TARGET_DIMS))
    parser.add_argument("--brand-profile", type=Path)
    parser.add_argument("--logo-image", type=Path)
    parser.add_argument("--logo-text", default="")
    parser.add_argument("--cta", default="")
    parser.add_argument("--footnote", default="")
    parser.add_argument("--accent", default="")
    parser.add_argument("--font", type=Path)
    args = parser.parse_args()

    if not args.src.is_file():
        parser.error(f"input image not found: {args.src}")

    info = apply_brand_stamp(
        args.src,
        args.dest,
        args.fmt,
        profile_path=args.brand_profile,
        logo_image=args.logo_image,
        logo_text=args.logo_text,
        cta_text=args.cta,
        footnote=args.footnote,
        accent_hex=args.accent,
        font_path=args.font,
    )
    print(json.dumps(info))


if __name__ == "__main__":
    main()
