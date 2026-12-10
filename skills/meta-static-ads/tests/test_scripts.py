#!/usr/bin/env python3
"""Unit tests for meta-static-ads scripts (offline, zero network or paid API calls)."""
from __future__ import annotations

import csv
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from PIL import Image, ImageDraw

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import analyze_gaps  # noqa: E402
import audit_assets  # noqa: E402
import lint_pack  # noqa: E402
import normalize_ads  # noqa: E402
import stamp_brand  # noqa: E402
import verify_text_ocr  # noqa: E402


def valid_prompt(hook: str = "Fast shipping in 48 hours", sub: str = "Backed by 30-day returns", cta: str = "ORDER NOW") -> str:
    return (
        "[FORMAT]\nSquare 1:1 (1080x1080) Meta feed ad.\n\n"
        "[STYLE]\nEditorial studio product hero on warm neutral backdrop.\n\n"
        "[SCENE]\nStudio shot of ceramic mug centered with soft natural window shadow.\n\n"
        "[PALETTE]\nBackground #F5F2EC, dark ink #141414, single accent CTA #E05A2B.\n\n"
        f"[TEXT]\nThe headline text reads exactly: «{hook}»\n"
        f"The secondary line reads exactly: «{sub}»\n"
        f"The call-to-action button text reads exactly: «{cta}»\n\n"
        "[COMPOSITION]\nTop-left brand logo, centered vertical stack, 35% open margin, bottom 15% clear.\n\n"
        "[QUALITY]\nCrisp commercial lighting and accurate typography.\n"
        "NEGATIVE: watermark, border frame, garbled text, distorted hands."
    )


class NormalizeAdsTests(unittest.TestCase):
    def test_dedupes_merges_dates_and_sorts_by_days_running(self) -> None:
        payload = {
            "output": {
                "page_name": "Acme Co",
                "ads": [
                    {
                        "ad_archive_id": "101",
                        "is_active": True,
                        "start_date": "2026-10-01",
                        "snapshot": {
                            "body": {"text": "Clean   desk setups."},
                            "title": "Shop Desks",
                            "cta_text": "Shop Now",
                            "link_url": "https://example.com/desks",
                            "display_format": "IMAGE",
                            "images": [{"original_image_url": "https://cdn.example.com/1.jpg"}],
                        },
                    },
                    {
                        "ad_archive_id": "102",
                        "is_active": False,
                        "start_date": "2026-09-15",
                        "end_date": "2026-10-05",
                        "snapshot": {
                            "body": {"text": "Clean desk setups."},
                            "title": "Shop Desks",
                            "cta_text": "Shop Now",
                            "display_format": "IMAGE",
                            "images": [{"original_image_url": "https://cdn.example.com/1.jpg"}],
                        },
                    },
                    {
                        "ad_archive_id": "103",
                        "is_active": False,
                        "start_date": "2026-11-01",
                        "end_date": "2026-11-10",
                        "snapshot": {
                            "body": {"text": "Short sprint ad."},
                            "title": "Sprint Offer",
                            "display_format": "VIDEO",
                        },
                    },
                ],
            }
        }
        raw_count, rows = normalize_ads.normalize_rows([payload], "Acme", date(2026, 11, 20), "treg")
        self.assertEqual(raw_count, 3)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["first_seen"], "2026-09-15")
        self.assertEqual(rows[0]["last_seen"], "2026-11-20")
        self.assertEqual(rows[0]["active"], "true")
        self.assertGreater(int(rows[0]["days_running"]), int(rows[1]["days_running"]))

    def test_unpacks_nested_result_results_wrapper(self) -> None:
        empty_wrapped = {"success": True, "result": {"success": True, "results": []}}
        raw_count, rows = normalize_ads.normalize_rows([empty_wrapped], "Acme", date(2026, 12, 10), "treg")
        self.assertEqual(raw_count, 0)
        self.assertEqual(rows, [])

        populated = {
            "result": {
                "page_name": "Acme Co",
                "results": [
                    {
                        "ad_archive_id": "555",
                        "is_active": True,
                        "start_date": "2026-11-01",
                        "body": "Direct API result wrapper test.",
                        "title": "Test Ad",
                    }
                ],
            }
        }
        raw_count2, rows2 = normalize_ads.normalize_rows([populated], "Acme", date(2026, 12, 10), "treg")
        self.assertEqual(raw_count2, 1)
        self.assertEqual(rows2[0]["ad_id"], "555")
        self.assertEqual(rows2[0]["days_running"], 39)


class AnalyzeGapsTests(unittest.TestCase):
    def test_detects_saturated_angles_and_own_winners(self) -> None:
        comp_rows = [
            {
                "competitor": f"Comp{i}",
                "category": "SaaS",
                "observed_status": "verified_capture",
                "primary_angle": "save time fast",
                "secondary_angle": "ai automation" if i == 0 else "",
                "likely_audience": "Ops",
                "sample_hook": f"Hook {i}",
                "inference_confidence": "high",
                "notes": "",
            }
            for i in range(3)
        ] + [
            {
                "competitor": "Comp4",
                "category": "SaaS",
                "observed_status": "verified_capture",
                "primary_angle": "transparent pricing",
                "secondary_angle": "",
                "likely_audience": "Founders",
                "sample_hook": "Flat rate forever",
                "inference_confidence": "high",
                "notes": "",
            }
        ]
        comp_report = analyze_gaps.analyze_competitors(comp_rows, sat_threshold=3)
        self.assertIn("save time fast", comp_report["saturated"])
        self.assertNotIn("transparent pricing", comp_report["saturated"])
        self.assertIn("transparent pricing", comp_report["underused_angles"])

        own_rows = [
            {"ad_id": "1", "active": "true", "days_running": "45", "headline": "Win", "lead_with": "proof", "what_lever": "speed", "who": "prospect", "when": "present", "angle": "speed-1", "awareness": "3"},
            {"ad_id": "2", "active": "true", "days_running": "12", "headline": "New", "lead_with": "proof", "what_lever": "speed", "who": "prospect", "when": "present", "angle": "speed-2", "awareness": "3"},
            {"ad_id": "3", "active": "false", "days_running": "5", "headline": "Old", "lead_with": "proof", "what_lever": "speed", "who": "prospect", "when": "present", "angle": "speed-3", "awareness": "3"},
        ]
        own_report = analyze_gaps.analyze_own_ads(own_rows, "Acme")
        self.assertEqual(len(own_report["winners_30d_plus"]), 1)
        self.assertIn("proof", own_report["overused"]["lead_with"])
        self.assertIn("offer", own_report["target_gaps"]["lead_with"])


class LintPackTests(unittest.TestCase):
    def test_valid_pack_and_opt_in_flags(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "assets").mkdir()
            (root / "assets" / "logo.png").write_bytes(b"fake")
            cell = {
                "id": "A1",
                "format": "feed-1x1",
                "render": {"aspect_ratio": "1:1"},
                "brand_assets": ["assets/logo.png"],
                "copy": {
                    "hook": "Fast shipping in 48 hours",
                    "sub": "Backed by 30-day returns",
                    "cta": "ORDER NOW",
                },
                "copy_pack": {
                    "primary_short": "Fast shipping in 48 hours backed by 30-day returns. Order now.",
                    "primary_medium": "Need fast ceramic mugs shipped reliably? Every order ships within 48 hours with 30-day returns.",
                    "primary_long": "Most custom mug orders take weeks to ship cleanly. Every order leaves our kiln in 48 hours and includes free 30-day returns. Tap Order Now.",
                    "headline": "48-Hour Mug Shipping",
                    "description": "Free 30-day returns",
                },
                "prompt": valid_prompt(),
            }
            report = lint_pack.lint_matrix({"cells": [cell]}, root, no_dashes=True, forbid_paid_engines=False)
            self.assertEqual(report["errors"], 0)
            self.assertEqual(report["warnings"], 0)

            # Paid engine mention is allowed by default, rejected when --forbid-paid-engines is enabled
            paid_cell = dict(cell, prompt=valid_prompt() + " Render via fal endpoint.")
            default_res = lint_pack.lint_matrix({"cells": [paid_cell]}, root, forbid_paid_engines=False)
            self.assertEqual(default_res["errors"], 0)
            strict_res = lint_pack.lint_matrix({"cells": [paid_cell]}, root, forbid_paid_engines=True)
            self.assertGreater(strict_res["errors"], 0)

            # Em dash caught when no_dashes=True, plus headline > 40 chars caught
            bad_copy = dict(cell["copy_pack"], headline="X" * 45, primary_short="Bad \u2014 dash")
            bad_cell = dict(cell, copy_pack=bad_copy)
            bad_res = lint_pack.lint_matrix({"cells": [bad_cell]}, root, no_dashes=True)
            self.assertEqual(bad_res["errors"], 2)


class VerifyTextOcrTests(unittest.TestCase):
    def test_score_and_evaluate_copy(self) -> None:
        copy = {
            "hook": "Downtown desk, $25. Free parking.",
            "sub": "1001 N. Orange Ave. Coffee and WiFi.",
            "cta": "GET A $25 PASS",
        }
        ocr_raw = "Downtown desk $25 Free parking\n1001 N Orange Ave Coffee and WiFi\nGET A $25 PASS\n"
        outcome = verify_text_ocr.evaluate_copy(copy, ocr_raw)
        self.assertEqual(outcome["status"], "PASS")

        broken_ocr = "Downtown desk $25\nRANDOM EXTRA GARBAGE TEXT HERE\n"
        bad_outcome = verify_text_ocr.evaluate_copy(copy, broken_ocr)
        self.assertEqual(bad_outcome["status"], "REVIEW")
        self.assertTrue(bad_outcome["extra_text"])

    def test_missing_tesseract_returns_exit_3(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            matrix_p = root / "matrix.json"
            matrix_p.write_text('{"cells": []}', encoding="utf-8")
            img_dir = root / "renders"
            img_dir.mkdir()
            with mock.patch.object(verify_text_ocr, "find_tesseract", return_value=None):
                with mock.patch.object(sys, "argv", ["verify_text_ocr.py", "--matrix", str(matrix_p), "--dir", str(img_dir)]):
                    with self.assertRaises(SystemExit) as ctx:
                        verify_text_ocr.main()
            self.assertEqual(ctx.exception.code, 3)


class AuditAndStampTests(unittest.TestCase):
    def test_audit_fit_converts_jpg_and_checks_dimensions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            renders = Path(tmp)
            src = renders / "A1.jpg"
            im = Image.new("RGB", (1024, 1024), (18, 18, 20))
            draw = ImageDraw.Draw(im)
            draw.rectangle([100, 120, 900, 420], fill=(245, 240, 230))
            im.save(src, format="JPEG", quality=92)

            out_png = audit_assets.fit_to_meta_png(src)
            self.assertEqual(out_png.name, "A1.png")
            self.assertFalse(src.exists())
            with Image.open(out_png) as checked:
                self.assertEqual(checked.size, (1080, 1080))

            report = audit_assets.audit_file(out_png, min_kb=1.0)
            self.assertEqual(report["dimensions"], "1080x1080")
            self.assertEqual(report["failures"], [])

    def test_stamp_brand_overlays_logo_and_wcag_pill(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = root / "raw.png"
            out = root / "locked.png"
            logo = root / "logo.png"
            profile = root / "brand-profile.json"

            Image.new("RGB", (1200, 1200), (24, 24, 28)).save(raw)
            logo_im = Image.new("RGBA", (180, 60), (0, 0, 0, 0))
            ImageDraw.Draw(logo_im).rectangle([10, 10, 170, 50], fill=(240, 240, 240, 255))
            logo_im.save(logo)

            profile.write_text(
                json.dumps(
                    {
                        "brand_name": "ExampleCo",
                        "palette": [{"role": "accent", "hex": "#DF9916"}],
                        "logo": {"image_path": "logo.png", "fallback_text": "ExampleCo"},
                        "legal": {"disclaimer_line": "100 Main St, Orlando, FL"},
                    }
                ),
                encoding="utf-8",
            )
            info = stamp_brand.apply_brand_stamp(
                raw, out, "feed-1x1", profile_path=profile, cta_text="BOOK A TOUR"
            )
            self.assertEqual(info["dimensions"], "1080x1080")
            self.assertEqual(info["cta_ink"], "#111111")
            self.assertTrue(out.is_file())


if __name__ == "__main__":
    unittest.main()
