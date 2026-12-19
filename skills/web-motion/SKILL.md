---
name: web-motion
description: Use when adding or changing motion on a website or web app — scroll reveals, parallax, pinned/scrubbed hero sequences, page and view transitions, marquees, text reveals, hover and magnetic effects, loaders. Covers choosing CSS-only vs GSAP/Lenis, ready recipes, performance on budget Android phones, and reduced motion. Not for video/reel export.
---

# Web motion

Motion must explain, guide or delight — never decorate for its own sake. One strong idea per section beats five small effects.

## 1. Pick the tier first

| Tier | Use when | Tools |
|---|---|---|
| **Light (default)** | Multi-tenant products, budget phones, any page that must load fast on 4G | CSS only: `@keyframes`, `transition`, `@starting-style`, scroll-driven animations (`animation-timeline: view()/scroll()`), View Transitions API, one shared IntersectionObserver |
| **Rich (opt-in)** | Showcase/portfolio sites, desktop-heavy audiences, a client who asked for cinematic | GSAP + ScrollTrigger, Lenis smooth scroll — loaded only on `(min-width: 900px) and (prefers-reduced-motion: no-preference)` |

Never ship framer-motion/three.js to a page that only needs reveals. Check what the project already uses (`grep -r "gsap\|framer-motion\|animation-timeline"`) and stay consistent.

## 2. Rules that always apply

- Animate only `transform`, `opacity`, `clip-path`, `filter` (sparingly). Never `top/left/width/height/margin` on scroll.
- Content must be visible without JS: hide-until-revealed only under a class/attribute the script adds (`[data-reveal]:not([data-in])` inside `@media (prefers-reduced-motion: no-preference)`).
- `prefers-reduced-motion: reduce` → no movement, no parallax, no autoplaying marquees; fades ≤150ms are fine.
- Wrap scroll-driven CSS in `@supports (animation-timeline: view())`; the fallback is the finished, static state.
- Durations: micro 120–200ms, UI 200–350ms, section reveals 500–800ms, hero sequences may be scrubbed. Ease-out for entrances (`cubic-bezier(.2,.7,.2,1)`), ease-in for exits.
- Stagger children 40–80ms; cap a stagger at ~8 items.
- No Lenis/smooth-scroll on touch devices. Never hijack scroll speed.
- Pointer effects (tilt, magnetic, cursor follow) only under `(pointer: fine)`.
- `will-change` only during the animation, never on dozens of elements.
- Cleanup: every observer, ticker, ScrollTrigger and listener is removed on unmount (`gsap.matchMedia()` / `ctx.revert()`).

## 3. Recipes

**Reveal on scroll (light):** one IntersectionObserver adds `data-in`; CSS:
```css
@media (prefers-reduced-motion: no-preference) {
  [data-reveal]:not([data-in]) { opacity: 0; transform: translateY(24px); }
  [data-reveal] { transition: opacity .7s cubic-bezier(.2,.7,.2,1), transform .7s cubic-bezier(.2,.7,.2,1); }
}
```
Use a data attribute, not className, in React (avoids hydration mismatch).

**Scroll-driven parallax (CSS):**
```css
@supports (animation-timeline: view()) {
  .parallax img { animation: drift linear both; animation-timeline: view(); animation-range: cover; }
  @keyframes drift { from { transform: translateY(-8%) scale(1.1); } to { transform: translateY(8%) scale(1.1); } }
}
```

**Pinned hero that opens into full screen:** sticky track (`height: 250svh`, child `position: sticky; top: 0; height: 100svh`) + `view-timeline: --hero block` on the track; animate `clip-path: inset(...)` and an inner `scale` from the timeline with `animation-range: contain 0% contain 100%`.

**Clip-path wipe/arch reveal:** animate `clip-path: inset(100% 0 0 0 round 1vw)` → `inset(0 round 1vw)`; arch = `ellipse()` or a rounded `inset` with large top radius.

**Marquee/ribbon:** duplicate the row once, `animation: slide 40s linear infinite` on `translateX(-50%)`; pause on hover and under reduced motion; `aria-hidden` on the duplicate.

**Text reveal:** split into words (not letters, for Indic scripts never split graphemes), wrap each in `overflow: clip` line masks, translate up 100%. Use `Intl.Segmenter` if splitting by grapheme.

**Page transitions:** View Transitions API (`document.startViewTransition`, or Next.js `experimental.viewTransition` / `<ViewTransition>` where supported); give shared elements matching `view-transition-name`.

**Entrances for popovers/dialogs:** `@starting-style` + `transition-behavior: allow-discrete` for `display`/`overlay`.

**Counters:** animate with `requestAnimationFrame` only when in view; final number present in HTML for SEO/no-JS.

**GSAP rich tier skeleton:**
```ts
const mm = gsap.matchMedia();
mm.add({ motion: "(prefers-reduced-motion: no-preference)", wide: "(min-width: 900px)" }, (ctx) => {
  if (!ctx.conditions?.motion) return;
  // ScrollTrigger timelines here; Lenis only if ctx.conditions.wide
});
return () => mm.revert();
```
Keep all page motion in one `Motion` component; sections only carry `data-*` hooks.

## 4. Performance budget

- Motion JS for the light tier: < 2 KB. Rich tier: GSAP core + ScrollTrigger only, dynamically imported.
- Test with Chrome DevTools CPU 6× slowdown + "Slow 4G": no dropped frames on scroll, INP < 200ms, CLS < 0.05.
- Images in animated frames: correct `sizes`, AVIF/WebP, `fetchpriority="high"` only on the LCP image. Do not animate the LCP element's opacity from 0 (it delays LCP).
- Max one infinite animation visible at a time.

## 5. Verify

Open the page in the browser pane at 375×812 and 1440×900, scroll through every section, screenshot key frames, then re-check with reduced motion emulated. Report what you saw, not what you expect.
