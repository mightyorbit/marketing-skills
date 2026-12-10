#!/usr/bin/env python3
"""Pre-flight linter for variation-matrix.json prompts, copy limits, and assets.

USAGE:
  python3 lint_pack.py --matrix variation-matrix.json [--assets-root DIR]
                       [--strict] [--no-dashes] [--forbid-paid-engines] [--json]
Exit codes: 0 clean (or warnings only); 1 errors or strict warnings; 2 invalid input.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

SECTIONS = ("FORMAT", "STYLE", "SCENE", "PALETTE", "TEXT", "COMPOSITION", "QUALITY")
ASPECT_BY_FORMAT = {"feed-1x1": "1:1", "feed-4x5": "4:5", "story-9x16": "9:16"}
COPY_LIMITS = {
    "primary_short": 125,
    "primary_medium": 200,
    "primary_long": 280,
    "headline": 40,
    "description": 30,
}
PAID_ENGINE_RE = re.compile(r"\b(?:fal|replicate|venice|kie)\b|(?:openai\s+images|midjourney)\s+api", re.I)


def has_engine_key(value: object) -> bool:
    if isinstance(value, dict):
        return "engine" in value or any(has_engine_key(v) for v in value.values())
    if isinstance(value, list):
        return any(has_engine_key(v) for v in value)
    return False


def lint_matrix(
    matrix: object,
    assets_root: Path,
    *,
    no_dashes: bool = False,
    forbid_paid_engines: bool = False,
) -> dict[str, object]:
    if not isinstance(matrix, dict) or not isinstance(matrix.get("cells"), list):
        raise ValueError("matrix must be a JSON object with a cells[] list")

    results = []
    seen_ids: set[str] = set()
    root_has_engine = has_engine_key({k: v for k, v in matrix.items() if k != "cells"})

    for index, cell in enumerate(matrix["cells"]):
        errors: list[str] = []
        warnings: list[str] = []
        if not isinstance(cell, dict):
            results.append({"cell": f"#{index + 1}", "errors": ["cell must be an object"], "warnings": []})
            continue

        cell_id = cell.get("id")
        if not isinstance(cell_id, str) or not cell_id.strip():
            errors.append("id is required")
            cell_id = f"#{index + 1}"
        elif cell_id in seen_ids:
            errors.append("id must be unique")
        seen_ids.add(cell_id)

        prompt = cell.get("prompt", "")
        if not isinstance(prompt, str):
            prompt = ""
        if not prompt.strip():
            errors.append("prompt is required")
        if re.search(r"<\s*fill\s+in", prompt, re.I):
            errors.append("prompt contains unresolved placeholder")
        if not 350 <= len(prompt) <= 6000:
            warnings.append("prompt length should be between 350 and 6000 characters")

        section_positions = []
        for sec in SECTIONS:
            marker = f"[{sec}]"
            pos = prompt.find(marker)
            if pos < 0:
                errors.append(f"missing {marker}")
            else:
                section_positions.append(pos)
        if len(section_positions) == len(SECTIONS) and section_positions != sorted(section_positions):
            warnings.append("prompt sections should appear in standard 7-section order")
        if not re.search(r"^\s*(?:\[NEGATIVE\]|NEGATIVE\b)", prompt, re.M | re.I):
            errors.append("missing NEGATIVE line")

        copy = cell.get("copy")
        if not isinstance(copy, dict):
            errors.append("copy object is required")
            copy = {}
        for field in ("hook", "sub", "cta"):
            val = copy.get(field, "")
            if field == "sub" and not val:
                continue
            if not isinstance(val, str) or not val.strip() or f"«{val}»" not in prompt:
                errors.append(f"{field} must appear verbatim inside guillemets («...»)")
        if len(str(copy.get("hook", "")).split()) > 10:
            warnings.append("on-image hook exceeds 10 words")

        copy_pack = cell.get("copy_pack")
        if isinstance(copy_pack, dict):
            for field, limit in COPY_LIMITS.items():
                text_val = copy_pack.get(field)
                if isinstance(text_val, str) and len(text_val) > limit:
                    errors.append(f"copy_pack.{field} exceeds {limit} chars ({len(text_val)})")

        if no_dashes:
            dash_targets = [copy.get(k, "") for k in ("hook", "sub", "cta")]
            if isinstance(copy_pack, dict):
                dash_targets.extend(str(v) for v in copy_pack.values() if isinstance(v, str))
            if any("\u2014" in str(t) or "\u2013" in str(t) for t in dash_targets):
                errors.append("em dash or en dash detected in copy")

        render = cell.get("render") or {}
        ratio = render.get("aspect_ratio") if isinstance(render, dict) else None
        if ratio not in ASPECT_BY_FORMAT.values():
            errors.append("invalid render.aspect_ratio (expected 1:1, 4:5, or 9:16)")
        expected_ratio = ASPECT_BY_FORMAT.get(str(cell.get("format", "")))
        if expected_ratio and ratio != expected_ratio:
            warnings.append(f"format {cell.get('format')} expects aspect_ratio {expected_ratio}")

        assets = cell.get("brand_assets", [])
        if not isinstance(assets, list):
            errors.append("brand_assets must be a list")
            assets = []
        if cell.get("style_ref"):
            assets = [*assets, cell["style_ref"]]
        for asset in assets:
            if not isinstance(asset, str) or not asset.strip() or not (assets_root / asset).is_file():
                errors.append(f"missing asset file: {asset}")

        if forbid_paid_engines and (has_engine_key(cell) or root_has_engine or PAID_ENGINE_RE.search(prompt)):
            errors.append("paid API engine fields or mentions are disallowed by --forbid-paid-engines")

        results.append({"cell": cell_id, "errors": errors, "warnings": warnings})

    return {
        "cells": results,
        "errors": sum(len(r["errors"]) for r in results),
        "warnings": sum(len(r["warnings"]) for r in results),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matrix", required=True, type=Path)
    parser.add_argument("--assets-root", type=Path)
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--no-dashes", action="store_true")
    parser.add_argument("--forbid-paid-engines", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    try:
        payload = json.loads(args.matrix.read_text(encoding="utf-8"))
        report = lint_matrix(
            payload,
            args.assets_root or args.matrix.parent,
            no_dashes=args.no_dashes,
            forbid_paid_engines=args.forbid_paid_engines,
        )
    except (OSError, ValueError) as exc:
        parser.error(f"invalid matrix input ({type(exc).__name__}: {exc})")

    print("cell | errors | warnings")
    for row in report["cells"]:
        print(f"{row['cell']} | {len(row['errors'])} | {len(row['warnings'])}")
        for msg in row["errors"] + row["warnings"]:
            print(f"  {msg}")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(1 if report["errors"] or (args.strict and report["warnings"]) else 0)


if __name__ == "__main__":
    main()
