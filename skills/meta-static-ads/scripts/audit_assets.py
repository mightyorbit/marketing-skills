#!/usr/bin/env python3
"""Inspect rendered static ads for Meta sizing, weight, contrast, and safe zones.

USAGE:
  python3 audit_assets.py --dir renders [--fit] [--json]
Exit codes: 0 no FAIL items (warnings allowed unless --strict); 1 any FAIL (or WARN with --strict); 2 bad input.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps, ImageStat

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
VALID_DIMS: dict[tuple[int, int], str] = {
    (1080, 1080): "1:1",
    (1080, 1350): "4:5",
    (1080, 1920): "9:16",
}


def nearest_meta_size(width: int, height: int) -> tuple[int, int]:
    ratio = width / max(1, height)
    return min(VALID_DIMS.keys(), key=lambda dims: abs((dims[0] / dims[1]) - ratio))


def fit_to_meta_png(image_path: Path) -> Path:
    with Image.open(image_path) as raw:
        rgb = raw.convert("RGB")
        target = raw.size if raw.size in VALID_DIMS else nearest_meta_size(*raw.size)
        if raw.size != target:
            fitted = ImageOps.fit(rgb, target, method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
        else:
            fitted = rgb
        out_path = image_path.with_suffix(".png")
        fitted.save(out_path, format="PNG", optimize=True)
    if image_path != out_path and out_path.is_file():
        image_path.unlink()
    return out_path


def audit_file(
    path: Path,
    *,
    min_kb: float = 50.0,
    max_mb: float = 8.0,
    min_contrast: float = 28.0,
    max_bottom_edge: float = 18.0,
) -> dict[str, object]:
    warnings: list[str] = []
    failures: list[str] = []

    size_bytes = path.stat().st_size
    size_kb = round(size_bytes / 1024.0, 1)
    if size_kb < min_kb:
        warnings.append(f"file size {size_kb} KB is under {min_kb} KB")
    if size_bytes > max_mb * 1024 * 1024:
        warnings.append(f"file size {size_kb} KB exceeds {max_mb} MB")

    with Image.open(path) as raw:
        w, h = raw.size
        if (w, h) not in VALID_DIMS:
            failures.append(f"unsupported dimensions {w}x{h} (expected 1080x1080, 1080x1350, or 1080x1920)")
        gray = raw.convert("L")
        contrast_sigma = round(float(ImageStat.Stat(gray).stddev[0]), 2)
        if contrast_sigma < min_contrast:
            warnings.append(f"low luminance contrast stddev={contrast_sigma} (<{min_contrast})")

        bottom_y = int(h * 0.85)
        bottom_band = gray.crop((0, bottom_y, w, h))
        edge_map = bottom_band.filter(ImageFilter.FIND_EDGES)
        bottom_edge_mean = round(float(ImageStat.Stat(edge_map).mean[0]), 2)
        if bottom_edge_mean > max_bottom_edge:
            warnings.append(
                f"bottom 15% safe zone shows high edge density={bottom_edge_mean} (>{max_bottom_edge})"
            )

    status = "FAIL" if failures else ("WARN" if warnings else "PASS")
    return {
        "file": path.name,
        "status": status,
        "dimensions": f"{w}x{h}",
        "aspect": VALID_DIMS.get((w, h), "custom"),
        "size_kb": size_kb,
        "contrast_sigma": contrast_sigma,
        "bottom_edge_mean": bottom_edge_mean,
        "failures": failures,
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", required=True, type=Path)
    parser.add_argument("--fit", action="store_true", help="Convert and center-crop to exact Meta PNG sizes")
    parser.add_argument("--min-kb", type=float, default=50.0)
    parser.add_argument("--max-mb", type=float, default=8.0)
    parser.add_argument("--min-contrast", type=float, default=28.0)
    parser.add_argument("--max-bottom-edge", type=float, default=18.0)
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    if not args.dir.is_dir():
        parser.error(f"directory not found: {args.dir}")

    candidates = sorted(
        p for p in args.dir.iterdir()
        if p.is_file() and not p.name.startswith(".") and p.suffix.lower() in IMAGE_EXTS
    )
    if not candidates:
        parser.error(f"no image files found in {args.dir}")

    if args.fit:
        processed = []
        for path in candidates:
            processed.append(fit_to_meta_png(path))
        candidates = sorted(set(processed))

    results = [
        audit_file(
            path,
            min_kb=args.min_kb,
            max_mb=args.max_mb,
            min_contrast=args.min_contrast,
            max_bottom_edge=args.max_bottom_edge,
        )
        for path in candidates
    ]

    counts = {
        "PASS": sum(1 for r in results if r["status"] == "PASS"),
        "WARN": sum(1 for r in results if r["status"] == "WARN"),
        "FAIL": sum(1 for r in results if r["status"] == "FAIL"),
    }

    if args.json:
        print(json.dumps({"summary": counts, "files": results}, indent=2))
    else:
        for r in results:
            print(
                f"{r['file']} | {r['status']} | {r['dimensions']} | {r['size_kb']} KB | "
                f"sigma={r['contrast_sigma']} | bottom_edge={r['bottom_edge_mean']}"
            )
            for msg in r["failures"] + r["warnings"]:
                print(f"  - {msg}")
        print(f"summary: {counts['PASS']} PASS, {counts['WARN']} WARN, {counts['FAIL']} FAIL")

    has_error = counts["FAIL"] > 0 or (args.strict and counts["WARN"] > 0)
    raise SystemExit(1 if has_error else 0)


if __name__ == "__main__":
    main()
