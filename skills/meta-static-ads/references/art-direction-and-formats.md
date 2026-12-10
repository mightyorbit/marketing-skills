# Art Direction & Visual Formats Reference (Stages 4 & 6)

## 1. Visual Format Diversity Menu

Never repeat one visual style across a multi-angle batch. Mix at least 4-5 distinct native and editorial formats matched to each angle:

1. **Real-Photo Hero:** Anchor on genuine site/product/space photography (`brand_assets`). Clean scrim behind headline, top-left brand logo, single-accent CTA pill. Mandatory when selling physical products, architecture, workspaces, or devices. Extend dark or directional gradient scrims across at least 60-65% of the frame width (or at least 8% past the rightmost text column edge) so headline and subline tails stay off bright sunlit highlights.
2. **Pattern-Interrupt Bold Statement:** Deep brand canvas (`#0F0F0F` or brand dark) with oversized clean sans typography, subtle hairline rule, short proof subline, and single-accent CTA. Strong for concrete numbers, local friction, or direct price hooks.
3. **Native iOS / Notes Card:** Authentic mobile notes card layout telling a sharp first-person realization or anti-corporate confession on light paper/grid texture. Keep UI minimal so the message stays readable at 150px thumbnail scale.
4. **Native Chat / SMS Thread:** Two-to-three realistic text bubbles showing a relatable peer recommendation or pain moment, anchored cleanly on brand neutrals with a clear CTA below.
5. **Editorial Spec / Breakdown Card:** Warm secondary tint card showcasing concrete specs, 3-4 verified bullet specs, transparent pricing, and clean margin typography. Great for SKU tiers, memberships, or technical offers.
6. **Split Comparison / Versus Grid:** Crisp two-column "Old Way vs New Mechanism" or category contrast on structured architectural lines, avoiding fake dashboards.
7. **Social Post / Review Card:** Realistic minimal social-post frame highlighting an unhyped insight, mechanism breakdown, or real verified customer experience (never invent fake quotes or revenue numbers).
8. **Single-Stat Data Spotlight:** One bold verified stat or cost breakdown rendered crisply with visual restraint and one accent CTA.

## 2. Invariant Art Direction Laws

- **Single Accent Conversion:** Reserve the brand's primary accent hex exclusively for the CTA pill or single focal trigger.
- **No Hallucinated Products or Logos:** Whenever showing the brand logo or physical product/space, supply the verified file paths in `brand_assets` and instruct the image generator to match them faithfully.
- **Mobile-First Readability:** Aim for 30-45% open negative space, strong figure-ground contrast (`>=7:1` hero, `>=4.5:1` subtext), and a single focal point.
- **Full-Bleed Framing:** Edge-to-edge bleed with zero outer white picture frames, mock browser bars, or watermarks.

## 3. Meta Placement Safe Zones

| Format Key | Target Pixels | Aspect Ratio | Protected Margin Rule |
|---|---|---|---|
| `feed-1x1` | `1080x1080` | `1:1` | Keep bottom `15%` (`162px`) clear of critical text; CTA sits above bottom `15%` |
| `feed-4x5` | `1080x1350` | `4:5` | Keep bottom `15%` (`202px`) clear of critical text; generous side margins (`>=72px`) |
| `story-9x16` | `1080x1920` | `9:16` | Keep top `220px` and bottom `220px` clear for Stories/Reels UI chrome |

## 4. Mandatory 7-Section Prompt Template

Every cell in `variation-matrix.json` must use these exact 7 ordered headers plus a `NEGATIVE:` block, and embed verbatim on-image strings inside `«...»` guillemets so `scripts/lint_pack.py` can verify exact text parity:

```text
[FORMAT]
Square 1:1 (1080x1080) Meta static feed ad, full-bleed edge-to-edge layout, mobile-first thumbnail legibility.

[STYLE]
Visual format name (e.g., Pattern-Interrupt Statement / Native Notes / Real-Photo Editorial). Describe lighting, paper/surface texture, typography weight, and grid discipline cleanly.

[SCENE]
Exact subject description. When using brand assets, explicitly state: match the exact logo and real environment/product shown in the attached reference files without inventing new logos or objects.

[PALETTE]
List exact hex values and roles from brand-profile.json: primary ground hex, primary ink hex, secondary surface hex, and single CTA accent hex used ONLY on the CTA button.

[TEXT]
The headline text reads exactly: «{HOOK}»
The secondary line reads exactly: «{SUB}»
The call-to-action button text reads exactly: «{CTA}»
Keep ALL text crisp, correctly spelled, and high contrast. Do not add any extra words, numbers, badges, or gibberish text.

[COMPOSITION]
Logo placement (small, top-left with breathing room, or clean minimal attribution on native social/notes formats), vertical alignment of hook > sub > CTA pill in one readable column, 30-45% open negative space, bottom 15% kept clear of critical typography. When placing text over photography, ensure any dark or tonal scrim extends at least 60-65% across the frame (or >=8% past the rightmost text edge) so subline tails never hit sunlit highlights.

[QUALITY]
Ultra-crisp commercial art direction, accurate kerning, balanced contrast, clean surfaces.
NEGATIVE: watermark, white outer border, duplicated logos, extra random labels, misspelled letters, garbled text, distorted hands, stock photo cliche, generic neon glow.
```
