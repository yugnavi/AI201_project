# diagrams/

Methodology figure for the drought early-warning study, **Version C (hybrid publication and communication)**.

```
diagrams/
├── methodology/hybrid/methodology_hybrid.{svg,pdf,png}   final figure (11.0 x 9.0 in; PNG at 300 dpi; smallest text 8.2 pt on the canvas)
├── source/
│   ├── make_methodology_hybrid.py                        editable source (matplotlib; one script writes all outputs)
│   ├── assets/logos/{c3s,noaa,psa}.png                   logos as supplied by the author
│   └── preview_grayscale.png                             QA preview only
└── documentation/
    ├── figure_captions.md
    ├── methodological_verification.md                    every element traced to code / manuscript, with inconsistencies
    └── diagram_quality_assessment.md                     review notes, scores, known weaknesses
```

Not produced (not requested): Versions A and B, `components/`, and `design_rationale.md`.

## Regenerate
```bash
.venv/bin/python diagrams/source/make_methodology_hybrid.py     # from the repository root
```
Coordinates are in inches on the final canvas. To change a label or move a box, edit the corresponding call (`block(...)`, `prep_box(...)`, `out_box(...)`, `chain` list). Fonts: Helvetica Neue, falling back to Arial then DejaVu Sans. SVG text stays as text, so the SVG renders with whatever font the viewer has.

## Before using in a manuscript
It is included in the paper as a rotated full-page figure (`paper/fig_method.tex`, PDF copied to `paper/figures/fig_methodology.pdf`). In print the smallest text is about 5.3 pt, which is small; see `documentation/diagram_quality_assessment.md`. Logo permissions are not cleared. After regenerating the figure, copy the PDF to `paper/figures/fig_methodology.pdf` again.
