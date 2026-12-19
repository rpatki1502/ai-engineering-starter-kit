---
name: motion-graphics
description: Use when making animated graphics for the web — SVG line drawing, animated logos and icons, morphing shapes, gradient/mesh/aurora backgrounds, particles and canvas effects, kinetic typography, Lottie, looping background video, animated festive or decorative ornaments. Covers technique choice, recipes, file-size limits and accessibility. For scroll/page motion choreography use web-motion.
---

# Motion graphics for the web

## 1. Choose the lightest technique that achieves the look

| Look | Technique | Weight |
|---|---|---|
| Line drawing, ornaments, rangoli/kolam, signatures, logos | Inline SVG + `stroke-dasharray/dashoffset` CSS animation | ~0 KB JS |
| Shape morph, icon state changes | SVG `<path>` with same point count + CSS `d:` transition (Chromium) or GSAP MorphSVG / flubber fallback | small |
| Soft gradient, aurora, glow backgrounds | Layered `radial-gradient` + animated `@property` custom properties (hue/position) or blurred blobs with `transform` | ~0 KB |
| Grain/noise texture | Tiny tiled PNG/SVG `feTurbulence` as a static overlay (never animate filters full-screen) | tiny |
| Particles, sparklers, confetti, petals, diyas | `<canvas>` 2D with a capped particle count (≤150 mobile, ≤400 desktop), paused when off-screen or tab hidden | 2–5 KB |
| Designer-made character/illustration animation | Lottie (`lottie-web` light player or `@lottiefiles/dotlottie-web`), `.lottie` file < 150 KB | 60–90 KB player |
| Photographic motion, cinemagraph | Muted looping `<video>` (H.264 MP4 + WebM/AV1), poster image, `playsinline muted loop autoplay`, < 2.5 MB, ≤ 8 s | network |
| True 3D | three.js / r3f only when 3D is the product; lazy-load after first paint, static image fallback | heavy |

## 2. Recipes

**SVG draw-on:**
```css
.draw path { stroke-dasharray: var(--len); stroke-dashoffset: var(--len); animation: draw 2.4s cubic-bezier(.6,0,.3,1) forwards; }
@keyframes draw { to { stroke-dashoffset: 0; } }
```
Set `--len` from `path.getTotalLength()` once, or use `pathLength="1"` on the path and dash values of `1`.

**Animated gradient with @property:**
```css
@property --a { syntax: "<angle>"; inherits: false; initial-value: 0deg; }
.aurora { background: conic-gradient(from var(--a), #f6c177, #eb6f92, #9ccfd8, #f6c177); filter: blur(60px); animation: spin 18s linear infinite; }
@keyframes spin { to { --a: 360deg; } }
```
Keep blurred layers small in DOM size and scale them up with `transform`.

**Kinetic type:** animate words/lines, not letters, for Devanagari, Telugu, Tamil, Kannada etc. — splitting letters breaks conjuncts and matras. Use `Intl.Segmenter` with `granularity: "grapheme"` if per-character is unavoidable.

**Canvas particle loop rules:** `devicePixelRatio` capped at 2; pause via IntersectionObserver + `visibilitychange`; one rAF loop per page; draw from a pre-rendered sprite, not paths per frame.

**Festive ornaments (Indian context):** marigold garlands, toran, diya flicker, rangoli draw-on, petals falling — prefer SVG/CSS; tie to a theme token so a shop can switch festival.

## 3. Rules

- Decorative graphics: `aria-hidden="true"`, `role="presentation"`; meaningful ones get a text alternative.
- Reduced motion: show the final frame (drawn line, static gradient, poster image). Never autoplay video or Lottie under `prefers-reduced-motion: reduce`.
- Nothing flashes more than 3 times per second.
- Pause everything off-screen. Give looping media a pause control if it lasts > 5 s and sits near content.
- Colours come from the site's design tokens, not hard-coded.
- Export check: SVGs run through SVGO; videos via ffmpeg (`-crf 28 -preset slow -movflags +faststart -an`); posters AVIF/WebP.

## 4. Verify

Screenshot the start, middle and end state in the browser pane, check CPU in DevTools Performance (main thread mostly idle during loops), and check the reduced-motion static state.
