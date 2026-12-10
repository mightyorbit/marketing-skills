#!/usr/bin/env python3
"""Analyze competitor ad saturation and own-account angle gaps into gap-report.json.

USAGE:
  python3 analyze_gaps.py --competitors data.csv [--own own-ads.csv --brand "Brand"]
                          [--creatives creatives/] [--saturation-threshold 3]
                          --out gap-report.json
Exit codes: 0 success; 2 invalid arguments or malformed CSV.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from normalize_ads import ALLOWED_DIMENSIONS, parse_active

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
CONFIDENCE_WEIGHT = {"high": 3, "medium": 2, "low": 1}


def clean(value: object) -> str:
    return "" if value is None else str(value).strip()


def norm_label(value: object) -> str:
    return " ".join(clean(value).casefold().split())


def analyze_competitors(rows: list[dict[str, str]], sat_threshold: int) -> dict[str, object]:
    total_rows = len(rows)
    competitors = sorted({clean(r.get("competitor")) for r in rows if clean(r.get("competitor"))})
    angle_rows: dict[str, list[dict[str, str]]] = defaultdict(list)

    for row in rows:
        primary = norm_label(row.get("primary_angle"))
        secondary = norm_label(row.get("secondary_angle"))
        if primary:
            angle_rows[primary].append(row)
        if secondary and secondary != primary:
            angle_rows[secondary].append(row)

    breakdown = []
    saturated = []
    for angle, entries in sorted(
        angle_rows.items(),
        key=lambda kv: (-len({norm_label(e.get("competitor")) for e in kv[1]}), -len(kv[1]), kv[0]),
    ):
        comps_for_angle = sorted({clean(e.get("competitor")) for e in entries if clean(e.get("competitor"))})
        share = round(len(entries) / total_rows, 4) if total_rows else 0.0
        verified_count = sum(1 for e in entries if clean(e.get("observed_status")).casefold() == "verified_capture")
        is_saturated = len(comps_for_angle) >= sat_threshold or share >= 0.40
        hooks = []
        seen_hooks = set()
        ranked_entries = sorted(
            entries,
            key=lambda e: (
                clean(e.get("observed_status")).casefold() == "verified_capture",
                CONFIDENCE_WEIGHT.get(clean(e.get("inference_confidence")).casefold(), 0),
            ),
            reverse=True,
        )
        for entry in ranked_entries:
            hook = clean(entry.get("sample_hook"))
            if hook and hook not in seen_hooks:
                seen_hooks.add(hook)
                hooks.append(
                    {
                        "competitor": clean(entry.get("competitor")),
                        "hook": hook,
                        "status": clean(entry.get("observed_status")) or "unspecified",
                    }
                )
        record = {
            "angle": angle,
            "row_mentions": len(entries),
            "distinct_competitors": len(comps_for_angle),
            "competitors": comps_for_angle,
            "row_share": share,
            "verified_captures": verified_count,
            "saturated": is_saturated,
            "sample_hooks": hooks[:5],
        }
        breakdown.append(record)
        if is_saturated:
            saturated.append(angle)

    return {
        "total_rows": total_rows,
        "distinct_competitors": len(competitors),
        "competitor_names": competitors,
        "saturation_rule": {
            "min_distinct_competitors": sat_threshold,
            "min_row_share": 0.40,
        },
        "top_angles": breakdown,
        "saturated": saturated,
        "underused_angles": [b["angle"] for b in breakdown if not b["saturated"]],
    }


def analyze_own_ads(rows: list[dict[str, str]], brand: str) -> dict[str, object]:
    total = len(rows)
    active_rows = [r for r in rows if parse_active(r.get("active", ""))]
    winners = []
    for row in active_rows:
        try:
            days = int(row.get("days_running") or 0)
        except ValueError:
            days = 0
        if days >= 30:
            winners.append(
                {
                    "ad_id": clean(row.get("ad_id")),
                    "headline": clean(row.get("headline")),
                    "days_running": days,
                    "angle": clean(row.get("angle")),
                }
            )

    dimension_counts: dict[str, dict[str, int]] = {}
    overused: dict[str, list[str]] = {}
    target_gaps: dict[str, list[str]] = {}

    for dim, allowed_vals in ALLOWED_DIMENSIONS.items():
        counts = Counter()
        for row in rows:
            val = clean(row.get(dim)).casefold()
            if val:
                counts[val] += 1
        dimension_counts[dim] = dict(counts.most_common())
        overused_vals = [
            k for k, v in counts.items() if total > 0 and (v >= 3 or (v / total) >= 0.35)
        ]
        if overused_vals:
            overused[dim] = overused_vals
        gaps = [candidate for candidate in allowed_vals if counts.get(candidate, 0) == 0]
        if gaps:
            target_gaps[dim] = gaps

    angle_counts = Counter(norm_label(r.get("angle")) for r in rows if clean(r.get("angle")))
    return {
        "brand": brand,
        "total_ads": total,
        "active_ads": len(active_rows),
        "winners_30d_plus": sorted(winners, key=lambda w: w["days_running"], reverse=True),
        "dimension_counts": dimension_counts,
        "angle_counts": dict(angle_counts.most_common()),
        "overused": overused,
        "target_gaps": target_gaps,
    }


def scan_style_refs(creatives_dir: Path | None) -> list[str]:
    if not creatives_dir or not creatives_dir.is_dir():
        return []
    return sorted(
        str(p.name)
        for p in creatives_dir.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--competitors", type=Path, help="Competitor ads CSV path")
    parser.add_argument("--own", type=Path, help="Normalized own-ads CSV path")
    parser.add_argument("--brand", default="", help="Advertiser brand name for own-ads summary")
    parser.add_argument("--creatives", type=Path, help="Optional folder of competitor screenshot captures")
    parser.add_argument("--saturation-threshold", type=int, default=3)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()

    if not args.competitors and not args.own:
        parser.error("provide at least one of --competitors or --own")
    if args.saturation_threshold < 1:
        parser.error("--saturation-threshold must be >= 1")

    report: dict[str, object] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }

    try:
        if args.competitors:
            with args.competitors.open(encoding="utf-8", newline="") as handle:
                comp_rows = list(csv.DictReader(handle))
            report["competitors"] = analyze_competitors(comp_rows, args.saturation_threshold)
        if args.own:
            with args.own.open(encoding="utf-8", newline="") as handle:
                own_rows = list(csv.DictReader(handle))
            report["own_coverage"] = analyze_own_ads(own_rows, args.brand)
        report["style_refs"] = scan_style_refs(args.creatives)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    except (OSError, csv.Error, ValueError) as exc:
        parser.error(f"failed to analyze gaps ({type(exc).__name__}: {exc})")

    comp_info = report.get("competitors", {})
    own_info = report.get("own_coverage", {})
    sat = comp_info.get("saturated", []) if isinstance(comp_info, dict) else []
    print(
        f"wrote {args.out}: competitor_rows={comp_info.get('total_rows', 0) if isinstance(comp_info, dict) else 0}, "
        f"saturated={len(sat)}, own_ads={own_info.get('total_ads', 0) if isinstance(own_info, dict) else 0}"
    )


if __name__ == "__main__":
    main()
