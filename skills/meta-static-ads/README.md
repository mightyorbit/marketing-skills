# meta-static-ads

An open-source, model-agnostic Meta static ads skill built by Mighty Orbit. It takes a product or service from offer stress-testing and live buyer/competitor research through angle differentiation, source-traced ad copy, 7-section image prompts, automated OCR/asset QA, and a structured review pack.

## Install

```bash
npx skills add mightyorbit/marketing-skills
```

Or copy this `meta-static-ads/` directory into your agent's skills folder (for example `~/.agents/skills/meta-static-ads/`).

## Prerequisites

- **Python 3.10+**
- **Pillow** (required for image dimension/contrast audits and deterministic brand overlays):
  ```bash
  pip install pillow
  ```
- **Tesseract CLI** (optional, required only for automated `scripts/verify_text_ocr.py` typography checks):
  - macOS: `brew install tesseract`
  - Ubuntu/Debian: `sudo apt-get install tesseract-ocr`

## Configure your stack (bring your own tools)

Copy `ops.example.md` to `ops.md` next to `SKILL.md` if you want workspace-specific defaults:

1. **Copy & strategy model:** Any frontier reasoning model you prefer.
2. **Image engine:** Any image generator, Figma export, or HTML-to-PNG pipeline. `SKILL.md` writes engine-neutral 7-section prompts and keeps generation behind a Phase 7 single-image smoke test gate.
3. **Ad Library & Voice-of-Customer source:** Plug in `treg.to`, `last30days-skill`, `Agent-Reach`, official Meta Ad Library exports, or saved JSON/CSV captures.

## Verification suite

Run all unit tests locally with zero external API calls:

```bash
python3 -m unittest discover -s tests -v
```

## Disclaimers

1. **Human-in-the-loop drafting only:** This skill generates research notes, ad copy packs, prompts, and local PNG drafts. It never launches ads, edits live Meta campaigns, or spends ad budget autonomously.
2. **Meta Ad Policy & regulated categories:** Built-in checks act as editorial guardrails, not legal or regulatory compliance review. Advertisers remain solely responsible for adhering to Meta Advertising Standards and any industry rules (health, medical devices, finance, housing, credit, employment, and Special Ad Categories).
3. **Claim & proof verification:** Source traceability tags (`[V]`, `[W]`, `[P]`, `[C]`) enforce discipline during drafting, but brand owners must verify every statistic, quote, pricing condition, and landing-page promise before publishing.
4. **Third-party data & API terms:** Users must comply with platform Terms of Service and API billing rules for any Ad Library, social research, or image generation providers they connect.
5. **AI typography limits:** Generative image models can still distort small text or logos. Always run the single-image smoke test, inspect rendered PNGs pixel by pixel, run `verify_text_ocr.py`, and use `stamp_brand.py` when crisp deterministic branding is needed.
