# Verification, Visual QA & Delivery Reference (Stages 7-8)

## 1. Automated Asset Verification

After rendering any PNG (starting with the single-image Stage 7 smoke test), run both deterministic scripts before judging the creative:

```bash
python3 scripts/audit_assets.py --dir renders --fit --json
python3 scripts/verify_text_ocr.py --matrix variation-matrix.json --dir renders --json
```

### Interpreting results

- **`audit_assets.py`:**
  - Enforces exact Meta pixel targets (`1080x1080`, `1080x1350`, or `1080x1920`). Passing `--fit` automatically cover-crops and converts JPEGs/WebPs/off-size renders into exact target PNGs.
  - Flags files under `50 KB` or over `8 MB`, flat low-contrast images (`sigma < 28`), and cluttered bottom `15%` safe zones.
- **`verify_text_ocr.py`:**
  - Compares OCR output against `hook`, `sub`, and `cta` in `variation-matrix.json`.
  - `PASS`: Text recognized accurately above threshold.
  - `REVIEW`: OCR confidence below threshold (common on bold colored CTA pills or textured native notes). **Do not regenerate blindly.** Open the PNG visually and verify every character word for word. If crisp and accurate, log `Resolved by eye: PASS`. If any letter is garbled or duplicated, mark for `REGEN` (up to `2` retries) or `OVERLAY`.
  - Exit code `3`: Tesseract binary is not installed; fall back to full manual pixel inspection.

## 2. Deterministic Brand Overlay (`scripts/stamp_brand.py`)

When an image model produces a compelling photograph or visual background but softens small footer text, logo marks, or CTA pill kerning, stamp crisp vector-grade elements cleanly on top using Pillow:

```bash
python3 scripts/stamp_brand.py \
  --in renders/cell-raw.png \
  --out renders/cell-locked.png \
  --format feed-1x1 \
  --brand-profile brand-profile.json \
  --logo-image assets/logo.png \
  --cta "GET A $25 PASS"
```

`stamp_brand.py` handles cross-platform sans-serif fonts, auto-computes WCAG luminance-contrasting ink (`#111111` or `#FFFFFF`) inside the CTA pill, and anchors overlays safely inside Meta placement bounds.

## 3. Five-Lens Critique Rubric (Stage 8)

Score every candidate creative `/10` across five distinct lenses and issue one verdict:

1. **Brand Fidelity:** Matches exact `brand-profile.json` hexes, single CTA accent, tone, and authentic logo/product assets. Any fabricated product or wrong logo is an automatic `CUT` or `REGEN`.
2. **Scroll-Stop UX:** Immediate hook clarity inside `0.5s`, legible at `150px` mobile feed thumbnail width, clear single CTA benefit.
3. **Visual Hierarchy & Contrast:** Clean `Hook > Sub > CTA` reading order, `>=7:1` headline contrast, `>=4.5:1` subtext, clear placement safe zones.
4. **Copy & Policy Integrity:** Verified `[V]/[W]/[P]/[C]` trace, zero fabricated stats/quotes, zero Meta policy flags, 100% landing-page congruence.
5. **AI Render Fidelity:** Clean spelling on every word, natural hands/faces if present, zero stray UI chrome or watermarks.

Verdicts:
- **`SHIP`**: Ready for owner ad-account review.
- **`OVERLAY`**: Strong scene/layout; fix typography or logo via `stamp_brand.py`.
- **`REGEN`**: Text distortion, layout collapse, or brand drift (max 2 retries per cell).
- **`CUT`**: Redundant angle or weak concept; park out of final batch.

## 4. Final Delivery Pack & Testing Plan

Deliver one clean summary and visual review page containing:
- Offer audit score (`/20`) and flagged proof/LP upgrades
- Angle matrix table (Value Lever x Frame x Timing x Visual Format x Source Tags)
- Full verified copy packs per variant with exact character counts
- Smoke-test & batch PNGs with `audit_assets.py`, `verify_text_ocr.py`, and 5-lens critique verdicts
- **Launch testing order:** Test all distinct angles side by side with equal budget first in a clean geographic/audience structure; once a winner establishes lower CPA / higher CTR, spin `4-6` hook or visual format iterations strictly around the winning angle.
