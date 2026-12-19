---
name: website-art-direction
description: Use before designing or restyling any website, landing page, portfolio or business site, and when a page looks generic, template-like or "AI-made". Covers choosing a visual concept, type scales and pairings, colour systems (OKLCH), layout composition and section rhythm, photo cropping and art direction, premium detail checklist, and how to make many sites look different from one component library.
---

# Website art direction

A great site starts from a concept, not from components. Write the concept in one line before coding: *"Warm brass and temple-cream, slow and reverent, big serif headlines over full-bleed ceremony photos."*

## 1. Concept → tokens

Decide these five, in order, and store them as CSS custom properties:
1. **Mood words** (3): e.g. reverent, warm, unhurried.
2. **Type pair**: display + text. Contrast in structure (serif display + grotesk text, or condensed sans + humanist serif). Max 2 families + 1 script font for Indian languages.
3. **Palette** in OKLCH: 1 ground, 1 ink, 1 accent, 1 muted, 1 line. Generate tints by changing L only. Check text contrast ≥ 4.5:1 (≥ 3:1 for ≥ 24px).
4. **Shape language**: radius (0 / 4px / 16px / pill / arch), border vs shadow, image frames.
5. **Motion character**: still, gentle, cinematic, playful (→ web-motion tier).

## 2. Typography

- Fluid scale with `clamp()`: e.g. `--step-5: clamp(2.8rem, 1.6rem + 5vw, 6.5rem)`; ratio 1.25 (calm) to 1.5 (editorial).
- Headlines: tight leading (0.95–1.1), negative tracking only for Latin display sizes; never letter-space Indic scripts.
- Body: 16–19px, line-height 1.5–1.7, measure 55–75ch.
- One italic/accent moment per section, not everywhere.
- Load fonts with `next/font` or self-hosted woff2 subsets, `display: swap`, preload only the hero face.

## 3. Layout and rhythm

- Vary section structure down the page: full-bleed → split → grid → quote → strip. Never three identical card grids in a row.
- Spacing scale (4/8-based) with fluid section padding `clamp(4rem, 8vw, 9rem)`.
- Use a 12-col grid but break it deliberately: overlapping image + text, offset columns, oversized numerals.
- First screen: one message, one action, one image. Phone first — test the hero at 375×812 before desktop.
- Every page ends with a clear next step (call, WhatsApp, book, enquire).

## 4. Images (the biggest quality lever)

- Pick hero photos with space for text, or put text beside, not on top of, busy photos.
- Crop by focal point: `object-position` per image; never cut faces, hands mid-gesture or the subject at the frame edge. Check every crop at phone and desktop.
- Consistent grading across a page (same warmth/contrast); a subtle overlay unifies mixed photos.
- `next/image` / `<picture>` with real `sizes`, AVIF/WebP, explicit dimensions, LCP image prioritised.
- No stock-photo clichés; no AI images presented as the owner's real work.

## 5. Avoid the generic look

Red flags: centred hero + 3 feature cards + gradient blob; emoji icons; purple-blue gradients by default; every element with the same radius and shadow; lorem-like copy ("Elevate your experience"). Replace with: specific copy, real photos, one bold typographic gesture, an unexpected but purposeful layout move, a signature detail (ornament, frame, cursor, number style).

## 6. Many sites from one library (variety system)

Keep content, structure and style separate:
- **Style preset** = tokens (type, palette, shape, motion, ornaments).
- **Section variant** = layout of one section (e.g. hero: full-bleed / split / arch / slideshow / editorial).
- **Composition** = ordered list of (section, variant).
Generate variety by combining presets × variants × palettes; when generating for a new owner, avoid the combination used by similar sites nearby. Always let the owner preview 2–3 options built from their own photos and words.

## 7. Premium details checklist

Focus rings styled, not removed · hover and active states on every control · favicon + app icons + OG image · 404 page in the site's style · consistent icon set (one stroke width) · real numbers formatted for the locale (₹1,25,000) · selection colour · scrollbar/overscroll not jarring · print-friendly contact page · no layout shift when fonts load.

## 8. Verify

Screenshot at 375, 768 and 1440 widths in the browser pane; compare against the one-line concept; fix the weakest section first.
