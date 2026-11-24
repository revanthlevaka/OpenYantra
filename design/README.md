# OpenYantra design: single source of truth

Edit only these two files:

- `tokens.json` -- colours (dark and light), hues, fonts, gradients, grid, icon rules, allowed text glyphs
- `icons.json` -- the 65 line icons (hue, ASCII fallback, concept, drawing)

Then run `python3 design/build.py`. It generates `design/generated/*` (SVGs, sprite, tokens.css, icons.js, icons.md),
`website/assets/design/*`, the token and icon sections of `website/visual-guide.html`, and `openyantra/glyphs.py`.
`python3 design/build.py --check` fails on drift; `tests/test_design_ssot.py` runs it, rejects any emoji in the repo
(except the legacy Chitrapat sheet-key literals) and checks page hues against the tokens.

Rules: no emoji anywhere; status in prose is a word; terminals use the ASCII tags from `glyphs.py`; allowed text glyphs are
`✓ ✗ ▶ ★ • → — ·`. Sheet keys keep their legacy glyph for storage compatibility and are displayed via
`openyantra.glyphs.sheet_label()` / `sheet_icon()`. The design-system library artifact mirrors these files.
