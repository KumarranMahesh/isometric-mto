# Sample drawings

Drawings used to exercise the app end to end.

- `field_isometric_sample.pdf` — a real, hand-drawn field isometric on grid
  paper with handwritten sizes, circled weld numbers and highlighted spool tags.
  The live Gemini 2.5 Flash pipeline reads its line number, drawing number and
  size callout and produces a structured take-off. This is the primary
  real-world test.
- `sample_iso_1.png` — 6"-P-1501-A1A-IH. Gate valve between two flanges, a tee
  branch with a flange, a concentric reducer, one field weld.
- `sample_iso_2.png` — 4"-P-2203-A1A-NI. Shorter run, one flanged gate valve.

The two PNGs are drawn programmatically by `generate_samples.py` (PIL, no CAD
dependency). They are not CAD-accurate and not to scale, but carry the features
the pipeline reads: an isometric route, symbols, a line number, a title block, a
BOM table.

With no `GEMINI_API_KEY` set, uploading any of these returns the clearly-labelled
mock MTO. With a key set, they go to Gemini; a hand-drawn field sheet is harder
for the model than a clean CAD plot, which is the point of the accuracy
discussion in the root README.

Regenerate the synthetic PNGs: `python generate_samples.py`
