---
name: indic-web-typography
description: Use when a website shows Hindi, Marathi, Sanskrit, Telugu, Tamil, Kannada, Malayalam, Bengali, Gujarati, Punjabi or Odia text, or mixes them with English — choosing fonts, pairing with Latin fonts, line-height, clipped matras/descenders, text splitting for animation, number and date formats, lang attributes and font loading. Also for Indian-market design conventions.
---

# Indian-language web typography

## 1. Fonts per script (all on Google Fonts, free)

| Script | Display | Text |
|---|---|---|
| Devanagari (hi, mr, sa, ne) | Rozha One, Yatra One, Tiro Devanagari Hindi, Kalam (hand) | Mukta, Hind, Noto Sans Devanagari, Baloo 2 (friendly) |
| Telugu | Ramaraja, Suranna, Tiro Telugu | Noto Sans Telugu, Mandali, NTR, Hind Guntur |
| Tamil | Tiro Tamil, Arima, Kavivanar | Noto Sans Tamil, Mukta Malar, Hind Madurai, Catamaran |
| Kannada | Tiro Kannada, Baloo Tamma 2 | Noto Sans Kannada, Hind |
| Malayalam | Manjari, Chilanka (hand) | Noto Sans Malayalam, Baloo Chettan 2, Gayathri |
| Bengali | Tiro Bangla, Galada | Hind Siliguri, Noto Sans Bengali, Baloo Da 2 |
| Gujarati | Rasa, Tiro Gujarati | Hind Vadodara, Mukta Vaani, Noto Sans Gujarati |
| Gurmukhi | Tiro Gurmukhi, Baloo Paaji 2 | Mukta Mahee, Noto Sans Gurmukhi |
| Odia | Baloo Bhaina 2 | Noto Sans Oriya |

Pair by matching x-height/stroke weight with the Latin font, or use a superfamily that covers both (Mukta, Hind, Baloo 2, Noto, Tiro). Put the Indic family in the same `font-family` stack after the Latin one so each script picks its own glyphs: `font-family: "Fraunces", "Tiro Devanagari Hindi", serif;`.

## 2. Rendering rules

- **Line-height ≥ 1.6 for Indic body text, ≥ 1.25 for display.** Matras (ि ी ु ू, Telugu/Kannada vowel signs) sit above and below; tight leading clips them.
- **Never `overflow: hidden` on a single line box with tight leading** (tickers, marquees, text masks): add vertical padding (`padding-block: .15em`) or use `overflow: clip` with `overflow-clip-margin`. Clipped descenders are the most common bug.
- **No `letter-spacing`** on Indic text, no `text-transform`, no faux bold/italic (`font-synthesis: none`). Uppercase-style labels: use weight or colour instead.
- **Don't split into letters** for animations — split by words, or graphemes with `Intl.Segmenter`.
- Set `lang` on every element in another language (`<span lang="hi">`) so screen readers and line-breaking work. `<html lang>` = the site's main language.
- Keep `word-break: normal`; use `overflow-wrap: anywhere` only for URLs/emails.
- Indic glyphs look smaller than Latin at the same px: bump Indic body ~1.05–1.1× via `size-adjust` in `@font-face` or a `:lang()` rule.

## 3. Loading

- `next/font/google` with `subsets: ["devanagari", "latin"]` etc., `display: "swap"`, `preload: false` for non-hero families, only weights actually used (usually 400/600/700).
- Self-hosted: woff2 split by `unicode-range` so English-only pages never download Indic files.
- Test fallback: system fonts on Android render Indic fine; make sure layout doesn't jump (set `size-adjust`/`ascent-override` on fallback faces).

## 4. Indian formatting and conventions

- Money: `new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 })` → ₹1,25,000. Lakh/crore wording where natural.
- Dates: `Intl.DateTimeFormat("en-IN" | "hi-IN", ...)`; show day names for bookings; IST explicit when time matters.
- Phone: show as `+91 98765 43210`; links `tel:+919876543210`, WhatsApp `https://wa.me/919876543210?text=...` (URL-encode text).
- Addresses: area/locality + landmark + city + PIN; map link.
- Native numerals (०१२, ౧౨౩) only if the owner wants them; default to Western digits.
- Colour meanings: saffron/marigold/vermilion = auspicious; white alone can read as mourning for ceremonies; green = fresh/organic/veg mark.

## 5. Verify

Render sample text with the longest stacked conjuncts (e.g. "क्ष्म्य", "శ్రీ", "ஸ்ரீ", "ಕ್ಷ್ಮ") in every heading size and every masked/animated container, at 375px, and zoom the screenshot to check nothing is clipped.
