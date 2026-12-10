# Mighty Orbit Marketing Skills

Open-source marketing agent skills built by [Mighty Orbit](https://mightyorbit.co). Compatible with Codex, Claude Code, Cursor, and any agent supporting the `SKILL.md` open skills standard.

## Install

```bash
npx skills add mightyorbit/marketing-skills
```

Or install selectively:

```bash
npx skills add mightyorbit/marketing-skills --skill meta-static-ads
```

## Available Skills

| Skill | Path | What It Does |
|---|---|---|
| `meta-static-ads` | [`skills/meta-static-ads/SKILL.md`](skills/meta-static-ads/SKILL.md) | End-to-end Meta (Facebook and Instagram) static ad creation: offer stress-testing, live brand DNA extraction, competitor/own-ad gap audits, Reddit voice-of-customer mining, non-overlapping multi-angle matrix, source-traced copy packs, 7-section image prompts, strict linting, smoke testing, and OCR/asset QA. |

## Prerequisites (`meta-static-ads`)

- **Python 3.10+**
- **Pillow** (for asset dimension, contrast, safe-zone audits, and optional PIL brand overlays):
  ```bash
  pip install pillow
  ```
- **Tesseract CLI** (optional, required only for local OCR verification via `verify_text_ocr.py`):
  - macOS: `brew install tesseract`
  - Ubuntu/Debian: `sudo apt-get install tesseract-ocr`

## Bring Your Own Stack (`ops.md`)

Every skill is model-agnostic and tool-agnostic out of the box. To set workspace preferences (copy model, image generation tool, Ad Library or voice-of-customer provider such as `treg.to`, `last30days-skill`, `Agent-Reach`, or Meta Ad Library exports), copy `skills/meta-static-ads/ops.example.md` to `skills/meta-static-ads/ops.md`.

## Disclaimers

1. **Human-in-the-loop drafting only:** These skills generate research notes, copy packs, prompts, and local PNG drafts. They do not launch live campaigns or spend ad budget autonomously.
2. **Meta Ad Policy & regulated verticals:** Built-in checks act as editorial guardrails rather than legal or regulatory compliance review. Advertisers remain solely responsible for adhering to Meta Advertising Standards and industry rules (health, medical devices, finance, housing, credit, employment, and Special Ad Categories).
3. **Claim & proof verification:** Source traceability tags (`[V]`, `[W]`, `[P]`, `[C]`) enforce evidence discipline during drafting, but brand owners must verify every statistic, quote, pricing condition, and landing-page promise before publishing.
4. **Third-party data & API terms:** Users are responsible for complying with platform Terms of Service and API billing for any external research, scraping, or image generation tools they connect.
5. **AI typography limits:** Generative image models can still distort small text or logos. Always run the Stage 7 single-image smoke test, inspect rendered PNGs pixel by pixel, run `verify_text_ocr.py`, and use `stamp_brand.py` where deterministic overlays are needed.

## License

MIT. See [LICENSE](LICENSE).
