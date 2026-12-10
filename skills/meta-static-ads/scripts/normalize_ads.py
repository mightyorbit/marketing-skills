#!/usr/bin/env python3
"""Normalize saved Meta Ad Library JSON exports into deduplicated CSV rows.

USAGE:
  python3 normalize_ads.py --in response.json [more.json ...] --brand "Brand Name" --out own-ads.csv
Exit codes: 0 success; 2 invalid arguments or input.
"""
from __future__ import annotations

import argparse
import csv
import json
from datetime import date, datetime, timezone
from pathlib import Path

COLUMNS = (
    "ad_id",
    "ad_library_url",
    "page_name",
    "active",
    "first_seen",
    "last_seen",
    "days_running",
    "format",
    "headline",
    "primary_text",
    "on_image_copy",
    "cta",
    "landing_url",
    "media_url",
    "source",
    "lead_with",
    "what_lever",
    "who",
    "when",
    "angle",
    "awareness",
    "notes",
)

ALLOWED_DIMENSIONS = {
    "lead_with": ["proof", "pain", "offer", "mechanism", "identity", "other"],
    "what_lever": [
        "dream_outcome",
        "nightmare",
        "likelihood",
        "risk",
        "speed",
        "time_delay",
        "ease",
        "effort",
    ],
    "who": ["prospect", "partner", "colleagues", "rivals"],
    "when": ["past", "present", "future"],
    "awareness": ["1", "2", "3", "4", "5"],
}

SOURCES = ["treg", "ad_library_export", "browser", "screenshot", "meta_api", "proven_ads"]


def extract_text(value: object) -> str:
    if isinstance(value, list):
        return extract_text(value[0]) if value else ""
    if isinstance(value, dict):
        return extract_text(value.get("text", ""))
    return "" if value is None else str(value).strip()


def pick_path(record: object, *paths: str) -> object:
    for path in paths:
        cur = record
        for part in path.split("."):
            if isinstance(cur, dict):
                cur = cur.get(part)
            elif isinstance(cur, list) and part.isdigit():
                idx = int(part)
                cur = cur[idx] if idx < len(cur) else None
            else:
                cur = None
        if cur not in (None, "", []):
            return cur
    return None


def parse_iso_date(value: object) -> str:
    if value is None or value == "" or isinstance(value, bool):
        return ""
    try:
        raw = str(value).strip()
        if isinstance(value, (int, float)) or raw.replace(".", "", 1).isdigit():
            return datetime.fromtimestamp(float(raw), timezone.utc).date().isoformat()
        return date.fromisoformat(raw[:10]).isoformat()
    except (ValueError, OverflowError, OSError):
        return ""


def parse_active(value: object) -> bool:
    return str(value).strip().casefold() in {"true", "1", "yes"}


def unpack_payload(payload: object) -> tuple[list[dict], str]:
    if isinstance(payload, list):
        ads, page_name = payload, ""
    elif isinstance(payload, dict):
        inner = payload
        for wrapper in ("output", "result"):
            if isinstance(payload.get(wrapper), dict):
                inner = payload[wrapper]
                break
        ads = inner.get("ads")
        if ads is None and isinstance(inner.get("results"), list):
            ads = inner["results"]
        if not isinstance(ads, list):
            raise ValueError("expected an ads or results list")
        page_name = extract_text(inner.get("page_name"))
    else:
        raise ValueError("expected JSON object or list of ad objects")
    if any(not isinstance(item, dict) for item in ads):
        raise ValueError("every entry in ads[] must be a JSON object")
    return ads, page_name


def normalize_ad(ad: dict, brand: str, today: date, source: str, page_fallback: str = "") -> dict[str, object]:
    row: dict[str, object] = dict.fromkeys(COLUMNS, "")
    ad_id = extract_text(pick_path(ad, "ad_archive_id", "adArchiveID", "adArchiveId", "id", "ad_id"))
    row["ad_id"] = ad_id
    row["ad_library_url"] = f"https://www.facebook.com/ads/library/?id={ad_id}" if ad_id else ""
    row["page_name"] = extract_text(pick_path(ad, "page_name", "pageName")) or page_fallback or brand
    active = parse_active(pick_path(ad, "is_active", "isActive", "active"))
    row["active"] = str(active).lower()
    first_seen = parse_iso_date(
        pick_path(ad, "start_date", "startDate", "start_date_string", "ad_delivery_start_time")
    )
    end_seen = parse_iso_date(
        pick_path(ad, "end_date", "endDate", "end_date_string", "ad_delivery_stop_time")
    )
    row["first_seen"] = first_seen
    row["last_seen"] = today.isoformat() if active else (end_seen or first_seen)
    row["primary_text"] = extract_text(
        pick_path(ad, "snapshot.body.text", "body.text", "body", "ad_creative_bodies.0", "primary_text")
    )
    row["headline"] = extract_text(
        pick_path(ad, "snapshot.title", "title", "link_title", "ad_creative_link_titles.0", "headline")
    )
    row["cta"] = extract_text(pick_path(ad, "snapshot.cta_text", "cta_text", "cta"))
    row["landing_url"] = extract_text(
        pick_path(ad, "snapshot.link_url", "link_url", "ad_creative_link_captions")
    )
    row["media_url"] = extract_text(
        pick_path(
            ad,
            "snapshot.images.0.original_image_url",
            "snapshot.videos.0.video_preview_image_url",
            "image_url",
        )
    )
    raw_fmt = extract_text(pick_path(ad, "display_format", "snapshot.display_format"))
    row["format"] = {
        "IMAGE": "Static",
        "VIDEO": "Video",
        "CAROUSEL": "Carousel",
        "DCO": "Carousel",
    }.get(raw_fmt.upper(), raw_fmt)
    row["source"] = source
    return row


def normalize_rows(
    payloads: list[object], brand: str, today: date, source: str = "treg"
) -> tuple[int, list[dict[str, object]]]:
    deduped: dict[tuple[str, str, str], dict[str, object]] = {}
    raw_count = 0
    for payload in payloads:
        ads, page_fallback = unpack_payload(payload)
        for ad in ads:
            raw_count += 1
            row = normalize_ad(ad, brand, today, source, page_fallback)
            key = (
                " ".join(str(row["primary_text"]).casefold().split()),
                " ".join(str(row["headline"]).casefold().split()),
                str(row["media_url"]).strip(),
            )
            if key in deduped:
                existing = deduped[key]
                starts = [d for d in (str(existing["first_seen"]), str(row["first_seen"])) if d]
                ends = [d for d in (str(existing["last_seen"]), str(row["last_seen"])) if d]
                existing["first_seen"] = min(starts, default="")
                existing["last_seen"] = max(ends, default="")
                existing["active"] = str(existing["active"] == "true" or row["active"] == "true").lower()
            else:
                deduped[key] = row

    for row in deduped.values():
        if row["first_seen"] and row["last_seen"]:
            days = (date.fromisoformat(str(row["last_seen"])) - date.fromisoformat(str(row["first_seen"]))).days
            row["days_running"] = max(0, days)

    ordered = sorted(
        deduped.values(),
        key=lambda r: int(r["days_running"]) if r["days_running"] != "" else -1,
        reverse=True,
    )
    return raw_count, ordered


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="inputs", nargs="+", required=True, type=Path)
    parser.add_argument("--brand", required=True)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--today", type=date.fromisoformat, default=date.today())
    parser.add_argument("--max", type=int, default=100)
    parser.add_argument("--source", choices=SOURCES, default="treg")
    args = parser.parse_args()
    if args.max < 0:
        parser.error("--max must be non-negative")
    try:
        payloads = [json.loads(p.read_text(encoding="utf-8")) for p in args.inputs]
        raw_count, rows = normalize_rows(payloads, args.brand, args.today, args.source)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(rows[: args.max])
    except (OSError, ValueError) as exc:
        parser.error(f"could not normalize input ({type(exc).__name__}: {exc})")
    print(f"rows in: {raw_count}; unique: {len(rows)}; written: {len(rows[: args.max])}")


if __name__ == "__main__":
    main()
