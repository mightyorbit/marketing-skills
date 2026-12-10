# Market Signal & Brand DNA Reference (Stage 3)

## 1. Live Brand DNA Extraction (`brand-profile.json`)

Pull colors, typography, official logos, and real photography directly from the official website CSS/HTML (or supplied brand kit). Never invent brand hexes, fonts, or physical products.

```json
{
  "brand_name": "",
  "site_url": "https://...",
  "scraped_date": "YYYY-MM-DD",
  "accent_archetype": "Trust | Urgency | Energy | Authority | Luxury",
  "tone": "Voice description from site headlines and copy",
  "do": ["Concrete brand behaviors and verified proof points"],
  "dont": ["Cliches, prohibited claims, formatting bans"],
  "palette": [
    {"role": "background_dark", "hex": "#...", "usage": "Primary dark canvas"},
    {"role": "light_surface", "hex": "#...", "usage": "Light card/ground"},
    {"role": "secondary", "hex": "#...", "usage": "Warm/secondary tint"},
    {"role": "muted_ink", "hex": "#...", "usage": "Metadata ink on light"},
    {"role": "accent", "hex": "#...", "usage": "CTA button ONLY"}
  ],
  "fonts": {
    "display_name": "",
    "display_path": "",
    "body_name": "",
    "body_path": ""
  },
  "logo": {
    "image_path": "assets/logo.png",
    "fallback_text": "",
    "placement": "top-left"
  },
  "brand_assets": {
    "product": ["assets/hero-photo.jpg"],
    "founder_or_spokesperson": [],
    "mood": []
  },
  "render": {
    "aspect_map": {"feed-1x1": "1:1", "feed-4x5": "4:5", "story-9x16": "9:16"}
  },
  "legal": {
    "disclaimer_line": "Verified address or required legal footnote"
  }
}
```

## 2. Own-Ads & Competitor Gap Audit

### Own-ads normalization (`scripts/normalize_ads.py`)

When the advertiser has previously run Meta ads, save Ad Library / export JSON and normalize:

```bash
python3 scripts/normalize_ads.py --in own_ads.json --brand "Brand Name" --out own-ads.csv --source treg
```

Tag normalized rows across `lead_with` (`proof|pain|offer|mechanism|identity|other`), `what_lever`, `who`, `when`, `angle`, and `awareness` (`1-5`) so `analyze_gaps.py` can detect active winners (`30+ days_running`) and fatigued repeats.

### Competitor CSV schema (`data.csv`)

Capture real active/inactive ads across 3-5 category or local competitors:

```csv
competitor,category,observed_status,primary_angle,secondary_angle,likely_audience,sample_hook,inference_confidence,notes
```

Then compute market saturation and white spaces:

```bash
python3 scripts/analyze_gaps.py \
  --competitors data.csv \
  --own own-ads.csv \
  --brand "Brand Name" \
  --saturation-threshold 3 \
  --out gap-report.json
```

How to apply `gap-report.json`:
- **`saturated`:** Angles used by `>=3` distinct competitors or `>=40%` of ads. Banned verbatim; usable only through a sharp contrarian inversion naming what everyone else hides.
- **`white_space` & `target_gaps`:** Unused or rare angles verified against real buyer pains. Build at least 50% of the ad pack here.
- **Inspiration rule:** Borrow structural pacing or visual energy only from competitor ads, never their claims, logos, colors, or copy wording.

## 3. Voice-of-Customer Mining (`voc.json`)

For cold audiences, pull Reddit or forum threads via category complaint queries (2-6 words, never solely the brand name). Write `voc.json`:

```json
{
  "pains": [
    {
      "pain": "Concise pain summary",
      "thread_count": 3,
      "quote": "Verbatim buyer quote under 25 words",
      "url": "https://www.reddit.com/..."
    }
  ],
  "desired_outcomes": ["In buyers' own words"],
  "buyer_phrases": ["Natural spoken phrases to reuse in hooks"],
  "gaps": ["Site promises unsupported by buyer urgency"],
  "thin": {"is_thin": false, "note": ""}
}
```

Non-negotiable VOC rules:
- Rank multi-thread pains above single-thread anecdotes.
- Discount promotional vendor comments and moderator boilerplate.
- Never turn third-party Reddit quotes into attributed brand testimonials or synthesize fictional personas.
