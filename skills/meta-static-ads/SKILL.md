---
name: meta-static-ads
description: >-
  Plan, write, prompt, and audit Meta (Facebook and Instagram) static image ads
  end to end: offer stress-testing, live brand DNA extraction, competitor/own-ad
  gap audits, Reddit voice-of-customer mining, multi-angle variation matrix,
  source-traced ad copy packs, 7-section image prompts, strict linting, smoke
  testing, OCR/asset audits, and 5-lens critique. Use when asked for Meta static
  ads, ad angles, image ad copy, primary text/headlines/descriptions, or a static
  creative pack. Not for video scripts, VSLs, or full landing page rewrites.
---

# Meta Static Ads

Build Meta static image ad packs that originate from diagnosis and real buyer evidence rather than generic templates. Every angle fills a different market gap, every claim traces to a real source, every visual uses the brand's actual identity and real assets, and every pack passes deterministic lint and pixel checks before delivery.

If an `ops.md` file exists next to this file, read it first for local model, image-engine, format, and house-style overrides. `SKILL.md` defines the creative methodology; `ops.md` defines workspace tooling.

## Non-Negotiable Rules

1. **Offer before ads:** Do not generate ad copy on a weak offer (`<=10/20` in Stage 2). Flag the structural gaps and propose concrete upgrades first.
2. **Real evidence only:** Never invent customer stats, testimonials, review scores, press logos, case studies, or synthetic personas. Every factual statement must carry a trace tag (`[V]`, `[W]`, `[P]`, or `[C]`), and missing proof is flagged rather than fabricated.
3. **Distinct angles across every cell:** Rewording one hook three times is one variant, not three. Each creative must occupy a distinct combination of value lever, audience frame, and timing.
4. **One congruent CTA:** Every ad points to what the landing page actually delivers, using the same mechanism name, promise, and conditions (such as pricing rules or guarantees).
5. **Real brand DNA & real assets:** Extract exact palette hexes, typography, logos, and genuine product/space photography from the brand's live site or supplied files. Never invent a logo or hallucinate a physical product.
6. **Reserve accent color for conversion:** Pick one primary CTA accent hex and avoid competing accents on decorative elements.
7. **Visual format diversity:** Never ship a batch built from one repeated visual template. Mix real photography, native social/message/note formats, editorial spec cards, comparisons, and bold typographic interrupts.
8. **Meta policy & human approval:** Avoid prohibited health/financial promises, body before/after comparisons, and personal-attribute callouts ("you who suffer from..."). Stop for human sign-off at every required STOP gate and never launch paid media autonomously.

## Reference Guides (Load On Demand)

- `references/research-and-gaps.md` (Stage 3: site brand scrape, ad-library gap audit, VOC synthesis schemas)
- `references/angles-and-copy.md` (Stages 4-5: awareness levels, angle grid, Meta char caps, 5-point copy diagnostic, compliance)
- `references/art-direction-and-formats.md` (Stages 4 & 6: 8 visual format recipes, safe zones, 7-section image prompt template)
- `references/review-and-qa.md` (Stages 7-8: OCR triage, deterministic PIL overlay, 5-lens critique rubric, testing plan)

## 8-Stage Pipeline

**Full Mode** targets ~12-24 matrix cells (6-8 angles across formats/styles). **Quick Mode** (use when asked for 5 creatives or a fast pack) builds **5 distinct angles** with the exact same research, copy, lint, and QA gates, stopping after **1 smoke-test render** in Stage 7 before batching the other 4.

| Stage | Deliverable | Hard Gate / STOP |
|---|---|---|
| 1. Brief & Proof Inventory | Confirmed brief + sourced proof list | Stop if ICP, offer, or LP URL is missing |
| 2. Offer Stress Test | `/20` score + verdict + gap list | Stop if score `<=10` (weak offer) |
| 3. Brand DNA & Research | `brand-profile.json`, `gap-report.json`, `voc.json` | Stop for waiver if zero competitor data |
| 4. Angle Strategy & Matrix | `variation-matrix.json` (distinct cells + formats) | No saturated angles without inversion |
| 5. Copy Drafting & Check | On-image + Meta copy pack per angle | 100% traced `[V]/[W]/[P]/[C]` + char caps |
| 6. 7-Section Prompts & Lint | Complete prompts + `lint_pack.py --strict` | Exit `0` required before rendering |
| 7. Smoke Test & Automated QA | 1 PNG + `audit_assets.py` + `verify_text_ocr.py` | **STOP:** human approves look before batch |
| 8. Batch, Critique & Delivery | Remaining PNGs + 5-lens critique + HTML/MD pack | Max 2 retries/cell; `SHIP / OVERLAY / REGEN / CUT` |

### Stage 1: Brief & Proof Inventory

Gather minimum inputs from user request, project files, or the live website before writing:
- **ICP:** Specific buyer segment, role/situation, and geography.
- **Offer:** Core product or service, transparent pricing, and delivery mechanism.
- **Outcome:** Measurable result or primary transformation.
- **Top pains:** Buyer frustrations in spoken language.
- **Sourced proof:** Concrete metrics, named clients (with consent), press/logo mentions, or dates/tenure, each paired with its exact URL or document source.
- **Destination:** Landing page URL and exact conversion action (purchase, day pass, tour, call, lead magnet).
- **Scope:** Format dimensions (`1:1`, `4:5`, `9:16`) and number of variants.

Flag any missing proof upfront so it is requested instead of fabricated.

### Stage 2: Offer Stress Test

Score the offer `/20` across four axes (`1` weak to `5` strong) with one-line evidence per axis:
1. **Outcome Clarity (1-5):** Specific, desirable result vs vague benefit.
2. **Credibility & Proof (1-5):** Third-party logos, measurable track record, testimonials, guarantees.
3. **Time to First Win (1-5):** How quickly the buyer experiences real value or a low-friction trial.
4. **Buyer Friction & Risk (1-5):** Pricing transparency, contract lock-in, setup effort, and risk reversal.

Verdict rules:
- **16-20 (Solid):** Proceed to Stage 3, while listing any missing proof upgrades for future iterations.
- **11-15 (Fixable):** Propose 2-3 surgical offer tweaks (never insert unapproved offer terms into copy) and proceed.
- **<=10 (Weak):** STOP and deliver concrete offer-rebuild recommendations before drafting ads.

### Stage 3: Market Signal Gathering

Load `references/research-and-gaps.md` and run three parallel tracks:
1. **Live Brand DNA Extraction (3a):** Fetch official site HTML/CSS and capture exact hex colors (identifying background grounds, text ink, and the single CTA accent), active font families, official logo, and genuine product/space images into `brand-profile.json`. Re-verify verbatim pricing, claims, and landing-page CTA structure live.
2. **Own-Ads & Competitor Gap Audit (3b):** Pull the brand's own active/inactive Meta ads (skip if new advertiser) and 3-5 local or category competitors using your configured Ad Library source. Normalize ad JSON via:
   ```bash
   python3 scripts/normalize_ads.py --in <ad-json...> --brand "<Brand>" --out own-ads.csv
   ```
   Build `data.csv` from captured competitor ads and run:
   ```bash
   python3 scripts/analyze_gaps.py --competitors data.csv [--own own-ads.csv --brand "<Brand>"] --saturation-threshold 3 --out gap-report.json
   ```
   Angles used by `>=3` competitors or `>=40%` of competitor ads are marked **saturated** and banned as straight claims (usable only with an explicit contrarian twist). Prioritize `white_space` and `target_gaps`. If zero competitor data can be gathered, STOP and ask the owner for an explicit waiver (labeling the pack `"not competitor-checked"`).
3. **Voice-of-Customer Mining (3c, recommended for cold traffic):** Search Reddit or social discussions using 8-12 category/complaint queries (avoid searching solely for small brand names). Synthesize ranked multi-thread pains, verbatim `<25`-word quotes, and thread URLs into `voc.json`. Buyer quotes inform wording and hooks only; never present them as brand testimonials.

### Stage 4: Angle Strategy & Variation Matrix

Load `references/angles-and-copy.md` and `references/art-direction-and-formats.md`.
- Diagnose market **Awareness Stage (Schwartz 1-5)** and **Sophistication (1-5)**. Cold buyers who know the solution category (e.g. coworking, agencies, SaaS tools) but not this brand sit at Stage 3, not Stage 4.
- Select **5 distinct angles** (Quick Mode) or **6-8 angles** (Full Mode), targeting at least 50% verified market white spaces (`[W]`) plus verbatim buyer pain (`[V]`) and hard site proof (`[P]`).
- Populate `variation-matrix.json` assigning each cell a distinct value lever, audience target, time frame, and visual format from the 8 format recipes (avoiding repeated visual templates across the pack). Include at least one clean single-variable test pair when running multiple variants per angle.

### Stage 5: Copy Drafting & Verification

For every cell, write both **on-image copy** and a congruent **Meta ad copy pack**:
- **On-image:** `hook` (targets `<=7-10` words for clean rendering), `sub` (one crisp proof/benefit line answering the hook), and `cta` (short ALL CAPS action + benefit).
- **Meta fields:** `primary_short` (`<=125` chars), `primary_medium` (`125-200`), `primary_long` (`200-280`, unless proven account controls demonstrate longer list/story formats win), `headline` (`<=40`), and `description` (`<=30`). Verify every character count mechanically.
- Tag every factual claim with `[V]`, `[W]`, `[P]` (+ source URL/date), or `[C]`. Run the **5-point copy check** (Agency/Subject, Single Awareness Stage, Pain->Desire flow, Concrete Specificity + Source Check, Spoken-Voice test) and check landing-page destination congruence.

### Stage 6: 7-Section Image Prompts & Strict Pre-Flight Lint

Populate each cell's `prompt` using the exact 7 ordered sections from `references/art-direction-and-formats.md` (`[FORMAT]`, `[STYLE]`, `[SCENE]`, `[PALETTE]`, `[TEXT]` with verbatim `«hook»`, `«sub»`, `«cta»`, `[COMPOSITION]`, `[QUALITY]`, and `NEGATIVE:`). Anchor product or physical-space cells on real reference photography supplied in `brand_assets`.

Run pre-flight lint (pass `--no-dashes` when house rules prohibit em/en dashes):
```bash
python3 scripts/lint_pack.py --matrix variation-matrix.json --assets-root . --strict [--no-dashes]
```
Fix every error and warning before generating any image.

### Stage 7: Smoke Test Render & Automated QA (STOP Gate)

Generate **one** image for Cell #1 using your configured image route (attaching real logo and product/space reference files where required). Convert/size to exact Meta PNG dimensions:
```bash
python3 scripts/audit_assets.py --dir renders --fit --json
python3 scripts/verify_text_ocr.py --matrix variation-matrix.json --dir renders --json
```
Open the PNG visually pixel by pixel to verify exact logo geometry, hex palette fidelity, CTA contrast, zero gibberish/extra text, and clean safe zones (bottom 15% clear on `1:1`/`4:5`; top & bottom 220px clear on `9:16`). If OCR reports `REVIEW` on stylized/pill text, inspect by eye and confirm whether letters are crisp. If text or branding is slightly soft on a strong scene, run `scripts/stamp_brand.py` to overlay crisp typography, CTA pill, and logo.

**STOP here in Quick Mode and Full Mode:** Present the smoke test render, Offer Audit, all 5 angles + full copy packs, proof gaps, and lint/OCR/audit outputs to the owner for approval before generating remaining images.

### Stage 8: Batch Generation, 5-Lens Critique & Delivery

Load `references/review-and-qa.md`. After owner approval:
1. Generate remaining cells one at a time, sizing with `audit_assets.py --fit` and running `verify_text_ocr.py` after each batch. Retry defective text/anatomy at most `2` times per cell.
2. Score every creative independently across the **5 review lenses** (Brand Fidelity, Scroll-Stop UX, Visual Hierarchy, Copy & Policy, Render Integrity) and assign one verdict: `SHIP`, `OVERLAY` (fix via `stamp_brand.py`), `REGEN`, or `CUT`.
3. Deliver the final creative pack (local review summary/HTML, approved PNGs, complete copy packs with exact character counts and source tags, flagged proof gaps, and a clear hook-first split-testing plan).
