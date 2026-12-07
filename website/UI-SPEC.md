# UI spec: Decoy MNIST annotation-budget study

## Audience and job

Readers are researchers in interpretable machine learning, starting with the paper's authors. In about a minute the page has to tell them three things: what the paper set out to do and how close our retrain came, what our extension measured (500 of 50,000 training images annotated, the input-gradient penalty against re-shading the same 500 images), and where to check it. The application is a case bench: pick a saved test image, see the exact image the models scored with its decoy swatch, compare two arms over the three seeds and export a case record that `tools/check_export.py` accepts.

## Direction

- Product: an independent check of one result from "Right for the Right Reasons", with real saved cases a reader can inspect.
- Character: exact, quiet, a little clerical.
- World: a scanned handwriting form. Graphite digits on paper, guide boxes printed in drop-out ochre, the ink a scanner is set to ignore. The paper's annotation matrix plays the same role: it marks pixels the network should ignore.
- Moments: the image plate (the real test image, white strokes on its black field, with the four corner zones drawn as ochre guides) and the one measured chart.
- Signature: drop-out ochre corner guides. They appear on the image plate and as the accent of the penalty arm in the chart, nowhere else.

## Type pairing

- Skia for headings, labels and controls, at weights 400 and 500. Skia is a humanist sans with flared strokes, close to form lettering.
- Palatino for running text, at 400, line height 1.6.
- PT Mono for digits, test indices and figures, with tabular figures.
- Fallbacks: Gill Sans or Trebuchet MS, then Georgia, then Menlo. No webfont download, so no layout shift from fonts.
- Scale (rem): 0.875, 1, 1.25, 1.563, 2, 2.5. Headings use size and colour for hierarchy, never weight 700 or more. Sentence case everywhere; no uppercase tracked labels.

## Palette with contrast

Measured by `python3 -m prt contrast website/palette.json` (WCAG 2.2: 4.5 for text, 3 for large text and UI lines).

| Role | Light | Dark |
|---|---|---|
| Page paper | #f5f6f3 | #16181b |
| Raised surface | #fcfcfa | #1f2226 |
| Primary text (graphite) | #22252a, 14.17 on paper | #e9e7e2, 14.39 on page |
| Secondary text | #474c54, 7.97 on paper | #c6c3bc, 10.11 on page |
| Muted text | #5c6169, 5.75 on paper | #a7a49e, 7.15 on page |
| Control border | #7b8088, 3.66 on paper | #8a8780, 4.96 on page |
| Accent, drop-out ochre (text and lines) | #7e6200, 5.33 on paper | #d9b04a, 8.69 on page |
| Accent button | white on #7e6200, 5.78 | #16181b on #d9b04a, 8.69 |
| Corner guides on the image plate | #e8b440 on #101112, 9.93 | same |

The accent marks the penalty arm, the selected case and the corner guides. Hairlines are the text colour at 12% opacity. No gradients, glows or coloured shadows.

## Spacing

A 4px grid, used through the steps 4, 8, 12, 16, 24, 32, 48 and 64 px (0.25 to 4 rem). Space inside a group is smaller than space between groups: 8 inside a facts list, 24 between blocks, 48 between sections. Controls are at least 44 px tall. Radii: controls 8, panels 12, the image plate 4.

## Layout archetype

Scanned form split. First screen: on the left the question, the paper's result in one sentence, our finding with its denominator (C1), the control's result (C5) and one action (open the case bench); on the right one saved case drawn on its plate with its caption. Below: the paper half (aim and method in plain terms, with disclosures for the motivation and Decoy MNIST and for the reproduction with C10), our half (the extension setting, C2 and the chart, with a disclosure for the chart values, corner weights, precision and fit; then the case bench), and a details section with disclosures for what was replicated, extended and built, the checks (C8, C9), methods and limits, not run (C11), evidence labels, and sources and licenses. The split uses `repeat(auto-fit, minmax(min(100%, 22rem), 1fr))`, so at 200% and 250% text it stacks into one column. Page padding is in px with `clamp`, so enlarged text keeps the reading width. Detail sits in disclosures so the page at 250% text on a phone stays under 16,384 px, the height at which a full-page Chrome capture starts to repeat tiles.

## Signature visualisation

The image plate: the exact Decoy MNIST test image the models scored, regenerated with the protocol's test-swatch rule (upstream `augment`, numpy seeded at 777) and checked against the stored labels, drawn pixel for pixel on a canvas. The four corner zones where the swatch can sit are outlined in drop-out ochre; the zone holding this image's swatch is drawn solid. Beside it: the label, the digit the swatch shade encodes, and each arm's prediction per seed.

## The one measured chart

Test accuracy of the three arms in seeds 1, 2 and 3 on the same 5,000 cohort images (C3), as a dot plot on a 0.5 to 1.0 axis: no annotation as a hollow circle, re-shading as a grey square, the penalty as an ochre diamond, with the penalty minus re-shading gap drawn as an ochre segment. Shape and label carry the arm, colour is a second cue. The chart has a minimum width of 37.5rem inside a scroll region, so its labels grow with the reader's text size. A values table sits in the disclosure under it. Prediction cells in the case bench stay neutral: the digit, then right, wrong, or wrong and follows the swatch.

## Control states

- Case buttons: idle (surface, hairline), hover (surface step, pointer devices only), focus (3px outline in the text colour), selected (`aria-pressed="true"`, a neutral surface step, an ochre left rule and an ochre index). Below 30rem wide the twelve buttons give way to one grouped select with the same cases.
- Compare select and buttons: idle, focus, disabled (playback buttons while not applicable).
- Data: loading (`aria-busy`, a status line), error (explained, with Retry), ready.
- Export: a plain button; the file name carries the test index.

## Motion

User-started playback only: "Step through cases" advances one case every 1.6 s, stops after the last case, pauses on a hidden tab and has Pause and Reset. Under reduced motion the play controls are hidden and the case list stays. No entrance animation, no hover scaling; colour transitions of 120 ms.

## Copy tone

Plain and specific, claim sentences quoted from claims.json, each number with its denominator. Headings name the setting they describe, so a claim about the 1% extension never sits under a heading about the paper's full-annotation run. No exclamation marks, no hype, no trailing periods on labels.

## References used

1. Unslop by Damir Sokolovsky (CC BY 4.0, commit 620163e), references/signs.md: one accent used rarely, no uppercase tracked labels, one main chart with a smaller table, quiet chrome. It set the accent budget and the label style.
2. The /ui skill's design-lead method: a token plan and one signature, boldness spent in one place. It set the plate as the single rich element.
3. Ross, Hughes and Doshi-Velez, arXiv 1703.03717v2, the Decoy MNIST description: a corner swatch whose shade encodes the digit in training. It chose the research object for the signature.
4. Upstream `decoy_mnist.py` `augment()` at commit d83a16ee4a989ba47ef1b1a43acc5f528a899b1f: the four corner zones and the shade rule 255 minus 25 times the digit. It set the geometry and the "swatch encodes" fact on the plate.
5. WCAG 2.2 success criteria 1.4.3 and 1.4.11: the 4.5 and 3 contrast floors used for every pair in palette.json.

## Accent change, 2 December

The first accent was drop-out red, #a80004. After the audit, on 2 December, it changed to drop-out ochre, #7e6200. The dark-scheme accent became #d9b04a, the plate guides #e8b440, and the word "red" in the plate's label and in the chart caption became "ochre". Layout, type, data, claims and the rest of the copy did not change. All 23 pairs in palette.json pass `prt contrast`.
