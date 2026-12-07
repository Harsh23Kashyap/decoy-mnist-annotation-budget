# Unslop review

Reference: Unslop by Damir Sokolovsky, CC BY 4.0, commit 620163e (skills/unslop/SKILL.md and references/signs.md). Credited in THIRD_PARTY_NOTICES.md.

## What was looked at

- qa/screenshots/desktop-home.png from QA run 1 (1440 px wide, full page), opened as an image.
- qa/screenshots/tablet-text-200.png and qa/screenshots/phone-text-250.png from QA run 2, each opened once as a tiled overview of the whole capture.
- That is 3 of the 3 screenshot views this stage allows. The captures from QA run 3, after the fixes below, were not opened; they were checked by measurement instead (last section).

## Direction

- Product: an independent check of one result from "Right for the Right Reasons", with saved test cases a reader can inspect and export.
- Character: exact, quiet, a little clerical.
- World: a scanned handwriting form, graphite on paper, guides in drop-out red.
- Moments: the image plate (the real test image with its swatch) and the one accuracy chart.
- Signature: drop-out red corner guides on the plate, echoed only by the penalty arm in the chart.

## Signs found and fixed

| Group | Sign | Where | Fix |
|---|---|---|---|
| Surfaces and color | Accent spread over too many things | Wrong predictions printed in red, selected case tinted red, plus the action link, export button, plate and chart | Prediction cells are neutral (digit, then "right", "wrong" or "wrong, follows the swatch" in muted text); the selected case keeps a red left rule and red index on a neutral surface step |
| Components | Chart labels collided | Seed 3 row: the values 0.5918, 0.7694 and 0.9252 sat on the 0.6, 0.8 and 0.9 tick labels | Rows and ticks re-spaced (viewBox 880 by 284); the chart has a minimum width of 37.5rem in a scroll region, so its labels grow with text size |
| Spacing | A list squeezed into a sliver | Bench facts beside the plate: "bottom right corner, shade encodes 9" broken over five hyphenated lines | Facts are a stacked list, label above value |
| Type | Hyphenation noise in wide paragraphs | Lead and paper paragraphs on desktop ("irrele-vant", "annotat-ed") | Manual hyphens from 48rem up; automatic hyphens stay on narrow screens |
| Components | Disclosures did not look clickable | Details summaries: `display: flex` removed the marker | Default marker restored |
| Layout | Enlarged-text capture repeated itself | phone-text-250.png was 32,400 px tall; after about 16,384 px Chrome repeated earlier tiles, so the lower half showed the top of the page again | Detail moved into disclosures, px page padding, shorter lead sentence: the page is now 14,843 px at 250% on a phone and 10,406 px at 200% on a tablet |
| Copy | Colon reveals | "Its proposal: ..." and "The question: ..." | Rewritten as plain sentences in the humanizer pass; factcheck.py reported all facts preserved |

QA run 1 also failed on text squeezed into narrow columns at 200% and 250% (rem padding ate the width) and on the reduced-motion path (a `display: flex` row ignored `hidden`). Both were fixed before QA run 2: px padding with `clamp`, and `[hidden] { display: none !important; }`.

## Signs checked and not present

No gradients, glows, blobs or coloured shadows; no emoji, sparkles or badges; no uppercase tracked labels; headings at weight 500, body at 400, no italic emphasis; no exclamation marks or hype words; radii 4, 8 and 12 by size, not pills; no looping, pulsing or entrance motion, no hover scaling, transitions on colour and border only; one number format per measure (accuracies at 4 decimals, corner ratios at 3) with tabular figures.

Template check: swapping the study name would not make the page fit another product. The plate shows a real Decoy MNIST test image with its decoy swatch, and the bench reports which arm followed the swatch.

## After the fixes

- QA run 3: 41 passed, 0 failed (qa/qa-report.json); runs 1 and 2 are in qa/history/.
- Measured in the built page: no horizontal overflow and no text narrower than 4 characters' width at 200% (tablet) and 250% (phone); page heights 10,406 px and 14,843 px, both under the 16,384 px capture limit.
- Not verified: how the final layout looks to a person (the run 3 captures were not opened), a spoken screen-reader session, and a usability session with people.

## Accent change after the audit

On 2 December the accent changed from drop-out red to drop-out ochre: #7e6200 in the light scheme, #d9b04a in the dark scheme and #e8b440 for the plate guides. Where the sections above say red, the page now uses ochre; the accent marks the same elements as before, layout and type are unchanged, and the only copy change is the colour word in the plate label and the chart caption.

- QA run 4 after the change: 41 passed, 0 failed (qa/qa-report.json; run 3 is in qa/history/). Lighthouse localhost lab: performance 100 and accessibility 100 on mobile and desktop, CLS 0.
- Opened as images: qa/screenshots/step-select-test-image-49.png (light scheme, 1440 by 900) and qa/screenshots/desktop-dark.png (dark scheme, full page). The ochre shows on the plate guides, the first-screen action link, the selected case's rule and index, the chart's penalty diamonds and gap segments, and the export button.
