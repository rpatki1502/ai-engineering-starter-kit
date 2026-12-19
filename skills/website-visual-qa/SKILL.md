---
name: website-visual-qa
description: Use after building or changing any website page, section or design, before calling it done — a screenshot-driven check across phone, tablet and desktop for layout breaks, cropped faces, clipped text, contrast, motion, reduced motion, performance (LCP, CLS, INP) and accessibility basics, then fixing what is found. Also use when the user says a page "looks off" or asks for a polish pass.
---

# Website visual QA

Judge from what the browser shows, never from the code alone. Report findings with screenshots.

## 1. Viewports (always all three)

375×812 (phone) · 768×1024 (tablet) · 1440×900 (desktop). Add 1920×1080 for full-bleed heroes and 320px width for the narrowest phones. Use the browser pane's `resize_window`, reload after each change, then reset to desktop.

## 2. Pass order

1. **First screen:** headline readable, one clear action visible without scrolling, hero photo crop keeps the subject (faces, hands, product) — zoom into the screenshot.
2. **Scroll every section:** screenshot each one. Look for overlaps, orphan words in headings, uneven gaps, images stretched or blurry, horizontal scroll (`document.documentElement.scrollWidth > innerWidth`).
3. **Text:** clipped descenders/matras in masks and tickers, line length, contrast (compute with `getComputedStyle` for doubtful pairs; ≥ 4.5:1 body).
4. **Interactive:** tap targets ≥ 44px, hover/focus states, menus open and close, forms show errors, WhatsApp/tel/map links have correct numbers and encoded text, no dead links.
5. **Motion:** scroll at normal speed — no jank, nothing stuck invisible; then emulate reduced motion and confirm everything is visible and still.
6. **States:** empty gallery, one review vs many, very long names, missing photo, Indic-language content.
7. **Console & network:** no errors, no 404 assets, fonts and images sized sensibly.

## 3. Performance and accessibility quick checks

Run in the page via `javascript_tool` or DevTools:
- LCP element and time (`PerformanceObserver` for `largest-contentful-paint`), CLS sum, long tasks.
- Every `img` has `alt` (decorative = `alt=""`), every form field has a label, one `h1`, headings in order, `lang` set, landmarks (`header`, `main`, `footer`), visible focus.
- If a Lighthouse or axe tool is available, run it; targets: Performance ≥ 90 mobile, Accessibility ≥ 95, CLS < 0.05.

## 4. Fix loop

Fix the most visible problem first, re-screenshot the same viewport, repeat. Stop when a full pass finds nothing new. In the summary list: what was checked, what was fixed, what still needs a human (e.g. "client to confirm photo belongs to them").
