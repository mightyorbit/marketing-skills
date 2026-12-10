#!/usr/bin/env python3
"""Verify rendered on-image copy locally with Tesseract OCR.

REVIEW outcomes require manual pixel inspection before regenerating, as OCR
frequently misreads stylized typography or pill buttons.

USAGE:
  python3 verify_text_ocr.py --matrix variation-matrix.json --dir renders
                             [--threshold 0.85] [--json report.json]
Exit codes: 0 all PASS; 1 REVIEW or MISSING; 2 invalid input; 3 tesseract unavailable.
"""
from __future__ import annotations

import argparse
import difflib
import json
import shutil
import subprocess
import tempfile
import unicodedata
from pathlib import Path

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
UNAVAILABLE_MSG = (
    "OCR unavailable: install tesseract CLI "
    "(macOS: brew install tesseract | Ubuntu/Debian: apt install tesseract-ocr)"
)


def find_tesseract() -> str | None:
    return shutil.which("tesseract") or shutil.which("/opt/homebrew/bin/tesseract")


def normalize_text(value: str) -> str:
    text = unicodedata.normalize("NFKC", value).casefold()
    text = text.translate(str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'}))
    text = "".join(" " if unicodedata.category(ch) == "Pd" else ch for ch in text)
    text = "".join(ch for ch in text if ch.isalnum() or ch.isspace() or ch in "%$")
    return " ".join(text.split())


def score_field(expected: str, ocr_text: str, threshold: float = 0.85) -> dict[str, object]:
    expected_norm = normalize_text(expected)
    expected_words = expected_norm.split()
    tokens = normalize_text(ocr_text).split()
    best_score = 1.0 if not expected_words else 0.0

    for size in range(max(1, len(expected_words) - 2), len(expected_words) + 3):
        for start in range(len(tokens) - size + 1):
            window = " ".join(tokens[start : start + size])
            ratio = difflib.SequenceMatcher(None, expected_norm, window).ratio()
            best_score = max(best_score, ratio)

    missing = list(dict.fromkeys(w for w in expected_words if w not in tokens))
    critical_missing = any(len(w) >= 4 or any(c.isdigit() for c in w) for w in missing)
    passed = best_score >= threshold and not critical_missing
    return {
        "score": round(best_score, 4),
        "missing_words": missing,
        "status": "PASS" if passed else "REVIEW",
    }


def evaluate_copy(copy: dict, ocr_text: str, threshold: float = 0.85) -> dict[str, object]:
    fields = {
        key: score_field(str(copy[key]), ocr_text, threshold)
        for key in ("hook", "sub", "cta")
        if copy.get(key)
    }
    extra_lines = []
    for line in ocr_text.splitlines():
        if len(normalize_text(line).split()) < 3:
            continue
        matched = any(
            max(
                score_field(str(copy[k]), line)["score"],
                score_field(line, str(copy[k]))["score"],
            )
            >= threshold
            for k in fields
        )
        if not matched:
            extra_lines.append(line.strip())

    all_passed = bool(fields) and all(val["status"] == "PASS" for val in fields.values())
    return {
        "status": "PASS" if all_passed else "REVIEW",
        "fields": fields,
        "extra_text": extra_lines,
    }


def inspect_image(
    image_path: Path, copy: dict, executable: str, threshold: float = 0.85
) -> dict[str, object]:
    from PIL import Image

    with tempfile.TemporaryDirectory(prefix=".ocr-", dir=image_path.parent) as tmp_dir:
        prepared = Path(tmp_dir) / "prepared.png"
        with Image.open(image_path) as img:
            rgb = img.convert("RGB")
            if min(rgb.size) < 1200:
                rgb = rgb.resize((rgb.width * 2, rgb.height * 2), Image.Resampling.LANCZOS)
            rgb.save(prepared)

        candidates = []
        for psm in (11, 6):
            try:
                proc = subprocess.run(
                    [executable, str(prepared), "stdout", "--psm", str(psm)],
                    capture_output=True,
                    text=True,
                    timeout=120,
                    check=True,
                )
                report = evaluate_copy(copy, proc.stdout, threshold)
                report["psm"] = psm
                candidates.append(report)
            except (OSError, subprocess.SubprocessError):
                continue

        if not candidates:
            return {"status": "REVIEW", "fields": {}, "extra_text": [], "error": "OCR execution failed"}

        return max(
            candidates,
            key=lambda r: (
                sum(float(f["score"]) for f in r["fields"].values()) / max(1, len(r["fields"])),
                sum(1 for f in r["fields"].values() if f["status"] == "PASS"),
            ),
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matrix", required=True, type=Path)
    parser.add_argument("--dir", required=True, type=Path)
    parser.add_argument("--threshold", type=float, default=0.85)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()

    if not 0.0 <= args.threshold <= 1.0:
        parser.error("--threshold must be between 0 and 1")

    tesseract = find_tesseract()
    if not tesseract:
        print(UNAVAILABLE_MSG)
        raise SystemExit(3)

    try:
        matrix = json.loads(args.matrix.read_text(encoding="utf-8"))
        if not isinstance(matrix, dict) or not isinstance(matrix.get("cells"), list):
            raise ValueError("matrix must contain a cells[] list")
        if not args.dir.is_dir():
            raise ValueError("--dir must point to an existing directory")

        images = sorted(
            p for p in args.dir.iterdir()
            if p.is_file() and not p.name.startswith(".") and p.suffix.lower() in IMAGE_EXTS
        )
        results = []
        for cell in matrix["cells"]:
            if not isinstance(cell, dict) or not isinstance(cell.get("id"), str) or not cell["id"]:
                raise ValueError("every cell needs a non-empty string id")
            if not isinstance(cell.get("copy"), dict):
                raise ValueError("every cell needs a copy{} object")
            match = next((p for p in images if p.stem == cell["id"]), None)
            if match:
                outcome = inspect_image(match, cell["copy"], tesseract, args.threshold)
            else:
                outcome = {"status": "MISSING"}
            results.append({"cell": cell["id"], **outcome})

        report = {"cells": results}
        if args.json:
            args.json.parent.mkdir(parents=True, exist_ok=True)
            args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    except (OSError, ValueError, ImportError) as exc:
        parser.error(f"failed OCR verification ({type(exc).__name__}: {exc})")

    for row in results:
        print(f"{row['cell']}: {row['status']}")
        for key, field in row.get("fields", {}).items():
            print(f"  {key}: {field['status']} score={field['score']:.3f}; missing={field['missing_words']}")
        if row.get("extra_text"):
            print(f"  warning: {len(row['extra_text'])} unmatched OCR line(s)")

    raise SystemExit(0 if all(r["status"] == "PASS" for r in results) else 1)


if __name__ == "__main__":
    main()
