# Logbook

Technical decisions and pivot points, each with the reasoning and the rejected
alternative.

## Detection plus reconciliation

Where domain knowledge lives. Option one: ask the LLM for the complete take-off,
gaskets and bolts included, and trust it. Option two: ask the LLM only for what
is on the sheet and compute the rest. I took the second. A model can read a
title block and count symbols, but "one gasket and one bolt set per flanged
joint" is a mechanical rule that belongs in code where it is testable and cannot
vary between runs. The same `reconcile` function runs on both the mock and the
Gemini output, so the provider cannot change the shape or the invariants of the
result.

## Gaskets and bolts: derive, do not ask

I removed gaskets and bolts from the response schema entirely and strip any the
model volunteers. Leaving them in invites two sources of truth. The rule (one
gasket and one bolt set per flange, grouped by size and class) matches the
standard convention: two flanges give two gaskets and two bolt sets.
`test_reconciliation.py::test_strips_model_supplied_consumables` pins it with a
bogus 99-gasket row that gets replaced by the derived count. Known gap: a
flanged valve bolted directly to equipment is a real joint the per-flange rule
misses; I kept the simple rule that matches the sample and documented the limit.

## Async job model over a single sync call

`POST /api/upload` returns a `job_id` and the client polls
`GET /api/mto/{job_id}`. The mock is instant, but Gemini takes a few seconds and
I did not want the request to block or the UI to sit on a dead spinner. A
synchronous `POST /api/extract` is also shipped for scripts and tests. The cost
is a polling loop and an in-memory store, fine for one instance; scaling would
swap the store for Redis and the executor for a queue without touching the
routes.

## Oversize returns 400, not 413

HTTP convention for an oversized body is 413. This API returns a structured
400 for files over the limit, so I return 400 with a message naming the limit
and the actual size. A deliberate, spec-driven deviation.

## Trust magic bytes, not the content-type header

`file_service` sniffs the leading bytes (`%PDF-`, PNG signature, JPEG SOI)
instead of the browser-supplied content type, which is trivial to spoof. A file
with valid bytes but a wrong declared type is accepted; `preprocess.normalize`
re-checks for `%PDF-` before choosing how to render.

## Mock seeded from file bytes, not a constant

A constant mock returns identical numbers for every upload, which looks broken
across two files. I seed it from a SHA-256 of the bytes and vary elbow count,
pipe length, valve count and field welds within bounded ranges: deterministic
per file, different across files. It runs through the same reconciliation and
Pydantic path as the live route, so it exercises the real downstream code rather
than shortcutting it.

## Gemini SDK lazy import, factory degrades to mock

`google-generativeai` is imported inside `GeminiProcessor.__init__`, not at
module top, so a machine without a key never needs it resolved. The factory
degrades: if the processor cannot be constructed, it logs the reason and returns
the mock instead of failing to boot. That is where "the app must never crash for
lack of a key" is enforced.

## NPS via lookup table, not a formula

NPS is a designator, not a diameter, and its relation to DN is not one formula
across the range (NPS 1/2 = DN 15, but NPS 14 = DN 350 = 14"). A lookup table is
honest and readable. `nps_to_inches` still parses fractions and mixed fractions
because sizes appear as `1/2` and `1-1/2` on real sheets.

## PDF at 200 DPI, images capped at 2000 px

Enough resolution to read dimension text and small symbols, but not so large
that a page render or a phone photo eats the token budget. Multi-page PDFs
render page one and attach a warning rather than silently dropping pages.

## PDF preview reuses the backend render

The frontend has no PDF renderer. Rather than add one, the backend keeps the PNG
it already rasterizes in preprocessing and serves it at
`GET /api/mto/{job_id}/image`; the preview shows it for every input type. The
reviewer sees the exact image the pipeline read, not the raw file.

## Plain CSS over Tailwind, and an editorial type system over SaaS slop

No component library: one hand-written stylesheet with CSS variables, nothing to
install or audit. The first visual pass was AI slop, though: indigo, gradients, a
gradient-filled logo, the same shadow on every element, rounded-everything, a
shimmer progress bar. Rebuilt it around an academic-journal system with
Elsevier/ScienceDirect as the reference: Source Serif 4 for headings and reading,
Source Sans 3 for UI chrome, tabular figures in the take-off table, ScienceDirect
teal for interactive elements, and a single sharp Elsevier-orange rule as the
accent. Structure comes from hairline rules, not shadowed cards; the one shadow
left is on the drawing preview, so elevation means something. Motion is one
staggered page-load, not scattered micro-interactions. Derived rows read as
italic muted text with an orange tag, so they parse as computed, not extracted.
Fonts are self-hosted through next/font, so there is no runtime Google
dependency.

## Version floors over exact pins

Exact pins (`pymupdf==1.24.7`, `pydantic==2.8.2`) have no Python 3.13 wheels, so
a fresh 3.13 install compiled from source and failed. I loosened to `>=` floors
that ship prebuilt wheels (`pydantic>=2.10`, `pymupdf>=1.25.1`, `fastapi>=0.115`,
`uvicorn>=0.32`), dropped uvicorn's `[standard]` binary extras, and moved
`google-generativeai` (which pulls grpcio) into an optional
`requirements-gemini.txt` so the core install stays light. The code uses only
stable APIs, so the floors do not change behaviour.

## Samples drawn with PIL

I drew two synthetic isometrics with PIL rather than bundling real CAD plots,
sidestepping licensing and keeping the files near 30 KB. They are not
CAD-accurate but carry what the pipeline reads: a route, symbols, a line number,
a title block, a BOM table.
