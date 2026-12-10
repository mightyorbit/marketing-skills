# Workspace Operations Config Example (`ops.md`)

Copy this file to `ops.md` beside `SKILL.md` to customize tools, models, and brand-delivery preferences without changing the core methodology. When `ops.md` exists, read it before Stage 1.

## 1. Models & Routing

- **Strategy & copy model:** Use the current session model (or name a preferred reasoning model here).
- **Concurrency:** Run one copy generation pass at a time so every angle stays distinct.

## 2. Image Generation & Formats

- **Image engine:** Specify your preferred generator (built-in image tool, OpenAI Image API, Gemini Image, fal.ai, Ideogram, Midjourney, or deterministic HTML/Figma).
- **Default format mix:**
  - Quick Mode: `1:1` (`1080x1080`) or brief-specified placement
  - Full pack: `60%` Feed `4:5` (`1080x1350`), `25%` Story `9:16` (`1080x1920`), `15%` Feed `1:1` (`1080x1080`)
- **Max retries per cell:** `2` retries for text rendering or visual defects before flagging for manual touch-up or `scripts/stamp_brand.py`.
- **Lint flags:** Add `--no-dashes` if your house style bans em/en dashes, or `--forbid-paid-engines` if your environment restricts pay-per-call image APIs.

## 3. Ad Library & Voice-of-Customer Sources

- **Own & competitor ads:** Specify how ads are pulled (for example: `treg.to` Meta Ad Library endpoints, official Meta Ad Library exports, or manually captured screenshots + `data.csv`).
- **Voice-of-customer research:** Specify Reddit/social sources (`last30days-skill`, `Agent-Reach`, `treg.to`, or saved JSON exports).

## 4. House Copy Formatting Defaults

*(Client-specific brand files always override these defaults.)*

- **Punctuation:** Plain hyphens for ranges (`3-5 days`), commas/colons/periods instead of em dashes or en dashes.
- **Primary text spread:** Mix short (`<=125` chars), medium (`125-200`), and long (`200-280`) variants, with the scroll-stop hook landing inside the first 125 characters before truncation.
- **CTA style:** Direct action + concrete benefit matching the landing page destination.

## 5. Quick Mode & Review Output

- **Quick Mode:** `5` distinct angles, same offer/research/lint/OCR quality gates, stopping at Stage 7 after `1` smoke-test image before generating the remaining `4`.
- **Review surface:** Local Markdown summary + self-contained responsive HTML review page (`index.html`) showing rendered PNGs, copy packs with character counts, and claim source tags.
- **Ad account safety:** Create nothing live automatically. If any ad objects are built via API later, default status is `PAUSED` and requires explicit human sign-off.
