# Quality assessment: Version C (hybrid), assessed 2026-12-08

These scores are the author's own judgement after inspecting renders. They are not evidence of scientific validity; the evidence is in `methodological_verification.md`.

## What was inspected
- Full-size PNG (300 dpi) viewed after each of several iterations (two layout versions in total); grayscale preview (`source/preview_grayscale.png`) viewed.
- Every box, arrow, label and number traced to code or manuscript (see verification file).
- The PDF was rasterised with poppler (`pdftoppm`) and matches the PNG. The SVG was only checked for live text (195 `<text>` elements); it was **not** opened in a browser or editor, so its font fallback is unchecked.

## Fixed during review
Version 1 (small text): overlapping badge, cramped chevrons, output title overlapping a bar, a clipped bullet. Version 2 (large text): arrow labels colliding with box edges, source tags overflowing their boxes, chevron labels overflowing, the last metric row touching the box edge, the prospective-forecast steps rebuilt as a 2 x 2 grid.

## Scores

| Criterion | Weight | Score | Basis |
|---|---|---|---|
| Scientific accuracy | 25 | 22 | All labelled facts traced; one element inferred (publication lag); exposure P simplified to "P(drought)" |
| Methodological completeness | 15 | 11 | Missing: Peirce skill, AUC and interval details, 187-case design, ONI-effect analysis, lag features |
| Correctness of connections | 15 | 13 | No crossings; one dashed ONI arrow into the whole frame instead of per model; no arrow for observed SPI-3 or for the association analysis |
| Layman interpretability | 15 | 11 | Plain tags (RULE-BASED, TRAINED, ZERO-SHOT) and stage subtitles help, but the figure is still dense |
| Visual hierarchy and storytelling | 10 | 8 | Framework is the centre; SPI-3 and safeguards are secondary |
| Publication readiness | 10 | 5 | Prints at about 5.3 pt in the manuscript (below the usual 6 pt minimum); logo permissions unchecked |
| Readability and accessibility | 5 | 3 | Grayscale preview keeps categories separable via text tags; smallest text prints at about 5.3 pt in the manuscript |
| Editability and reproducibility | 5 | 5 | One script regenerates all outputs; SVG text is live text |
| **Total** | 100 | **77** | 22+11+13+11+8+5+3+5 |

## Readability at publication size
Canvas 11.0 x 9.0 in. Type scale on the canvas: smallest text 8.2 pt, body 8.4, model names 8.8, box titles 9.4, stage headings 10.2.
In the manuscript (IEEEtran, text width 7.16 in) the figure is a rotated full-page figure (`paper/fig_method.tex`, `sidewaysfigure*`). The caption shares the rotated page with the figure, so the figure can be at most about 0.81 x 7.16 = 5.8 in high (a larger size ran off the page, checked by compiling). That is a scale of 0.64, so the smallest text prints at **about 5.3 pt**, body text about 5.4 pt, box titles about 6.1 pt and stage headings about 6.6 pt. This is below the usual 6 to 7 pt minimum for figure text. It is readable on a full-page view or on screen, but small in print.
Options to raise it: (a) cut more content so a canvas of roughly 11 x 7.5 in can carry the same type size (scale 0.8); (b) shorten the caption to two lines and describe the figure in the body text (gains about 0.3 in of height, to about 5.5 pt); (c) drop panel B from this figure and give it its own figure. Not done, because each changes content, not layout.
To get the larger type the figure was already re-laid out and **content was cut**: script names and several metric details no longer appear (AUC, 95% intervals, interval coverage), the figure caption carries them, and many labels were shortened. See `methodological_verification.md`.

## Unresolved
- Logo permissions (NOAA, PSA, Copernicus C3S) are not cleared.
- The "Not addressed: data revisions and publication lag" statement is not in the manuscript.
- Helvetica Neue was not available on every system; the SVG falls back to Arial or DejaVu Sans if it is missing.
