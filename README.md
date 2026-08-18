# Isometric to MTO

Upload one piping isometric drawing (PNG, JPG or PDF); get back a structured
Material Take-Off: pipe by length, fittings, flanges and valves by count, with
gaskets and bolt sets derived per flanged joint. Next.js frontend, FastAPI
backend, a vision-LLM extraction step that falls back to a deterministic mock
when no API key is present.

The app runs with zero credentials. With no `GEMINI_API_KEY`, every upload is
served by a mock pipeline that returns a realistic, clearly-labelled sample so
the whole flow is testable. Drop a free Google AI Studio key into
`backend/.env` and the same code path routes to Gemini 2.5 Flash instead.

## Architecture

```
  browser
    │  drag/drop PNG · JPG · PDF  (client validates type + <20 MB)
    ▼
+-----------------------------------------------------------+
|  Next.js  (App Router, TypeScript, plain CSS)             |
|    UploadZone --POST /api/upload--> job_id                |
|    poll GET /api/mto/{job_id} until done                 |
|    render: DrawingPreview | MetaPanel | Summary | Table  |
|    Export CSV -> GET /api/mto/{job_id}/csv               |
+---------------------------┬-------------------------------+
                            │  multipart
                            ▼
+-----------------------------------------------------------+
|  FastAPI                                                  |
|                                                          |
|  routes/mto.py ── file_service: sniff magic bytes,       |
|      │            enforce type + size (oversize -> 400)  |
|      ▼                                                   |
|  job_store (in-memory)  ──►  ThreadPoolExecutor          |
|                                   │                      |
|                                   ▼                      |
|              pipeline_service._run                       |
|   ┌─────────────┬──────────────┬───────────────────┐    |
|   │ preprocess  │  extract      │  reconcile        │    |
|   │ PDF/img     │  MockProcessor│  strip model      │    |
|   │ → PNG,      │  OR Gemini    │  gaskets/bolts,   │    |
|   │ cap 2000px  │  2.5 Flash    │  derive 1 gasket  │    |
|   │             │  (vision +    │  + 1 bolt set per │    |
|   │             │  JSON schema) │  flange, renumber,│    |
|   │             │  → Pydantic   │  recompute totals │    |
|   └─────────────┴──────────────┴───────────────────┘    |
+-----------------------------------------------------------+
```

The pipeline is "detection plus reconciliation". Detection is whatever the
extractor can read off the sheet. Reconciliation is deterministic domain logic
that runs regardless of the extractor: it derives the joint consumables that
are almost never drawn, forces the pipe-by-length / count-by-item convention,
renumbers, and recomputes the summary so totals always match the item list.
The same reconciliation runs on both mock and Gemini output, so switching
providers cannot change the shape or the invariants of the result.

## Setup

Requirements: Python 3.11-3.13 and Node 18+ (tested on Python 3.11/3.13 and
Node 22). The requirements use `>=` version floors so pip fetches a prebuilt
wheel for your interpreter rather than compiling from source.

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate            # Windows PowerShell: .\venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env                 # optional; leave GEMINI_API_KEY blank for mock
uvicorn app.main:app --reload --port 8000
```

Backend is at http://localhost:8000, interactive docs at
http://localhost:8000/docs, health at http://localhost:8000/api/health.

The mock pipeline runs with just the core requirements above. To use the live
Gemini path, add the optional SDK and set a real key:

```bash
pip install -r requirements-gemini.txt
# then set GEMINI_API_KEY in backend/.env (key from aistudio.google.com/apikey)
```

### Frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local     # NEXT_PUBLIC_API_BASE=http://localhost:8000
npm run dev
```

App is at http://localhost:3000. Upload `samples/sample_iso_1.png` to see the
full flow. The UI is responsive: the two-column results collapse to one column
on tablets, and the take-off table becomes stacked cards on phones.

### Docker (optional)

```bash
docker compose up --build
```

Frontend on 3000, backend on 8000. Pass `GEMINI_API_KEY` through the
environment to enable live extraction.

### Tests

```bash
cd backend
pip install -r requirements.txt
pytest
```

The tests cover model validation, unit conversion, the reconciliation logic
(gasket/bolt derivation, grouping, renumbering, summary), the Gemini JSON
parsing (via a mocked response), and the endpoints (health, sync extract, async
upload/poll, CSV, image, oversize 400, unsupported type 415, unknown job 404).

## Deployment

The easiest split is a managed host for each half. Both have free tiers.

Backend on Render (or Railway/Fly):
- New Web Service from the repo, root directory `backend`.
- Build: `pip install -r requirements.txt`
- Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Env vars: `GEMINI_API_KEY` (optional), `CORS_ORIGINS` set to your frontend URL.

Frontend on Vercel:
- Import the repo, root directory `frontend`.
- Env var: `NEXT_PUBLIC_API_BASE` set to the backend URL from above.
- Vercel auto-detects Next.js; no other config needed.

With no `GEMINI_API_KEY` the deployed app still runs on the mock, so it is safe
to ship first and add the key later. Set `CORS_ORIGINS` on the backend to the
exact Vercel URL, otherwise the browser blocks the API calls.

## Environment variables

Backend reads these from `backend/.env` (see `backend/.env.example`):

- `GEMINI_API_KEY` — Google AI Studio key. Blank means the mock pipeline runs.
- `GEMINI_MODEL` — vision model id, default `gemini-2.5-flash`.
- `MAX_UPLOAD_MB` — server-side size cap, default 20.
- `CORS_ORIGINS` — comma-separated allowed origins, default the Next dev server.

Frontend reads `NEXT_PUBLIC_API_BASE` (see `frontend/.env.local.example`),
default `http://localhost:8000`. No secret ever reaches the frontend.

## How the AI pipeline works

Pre-processing normalizes every input to a single PNG. PDFs get their first
page rendered at 200 DPI with PyMuPDF; images are converted to RGB and capped
at 2000 px on the long edge so a phone photo does not blow the token budget.
Multi-page PDFs render page one and attach a warning.

Extraction sends the PNG plus a system prompt to Gemini 2.5 Flash with a
strict response schema (`response_mime_type=application/json`,
`response_schema=...`), so the output is parsed as JSON rather than scraped
from prose. The prompt tells the model to read the title block and line number
into metadata, count fittings/flanges/valves, sum dimensioned pipe lengths, and
crucially to *not* emit gaskets or bolts, because those are derived downstream
more reliably than a model can count them. The full prompt and schema are in
`TECHNICAL_DOCUMENTATION.md`.

Validation and reconciliation turn the raw JSON into a `MTOResult`. Every item
passes through Pydantic, which enforces the domain rules (pipe must be metres
and carry a length, confidence in [0,1], and so on). Reconciliation then
derives one gasket and one stud-bolt set per flanged joint, grouped by size and
pressure class, normalizes sizes to inch-mark form, renumbers, and recomputes
the summary.

The fallback is not an afterthought. `pipeline/factory.py` picks the processor
once at startup: key present routes to Gemini, key absent routes to the mock,
and a Gemini that fails to construct (missing SDK, bad key) logs the reason and
degrades to the mock instead of failing to boot. The mock produces a real
6"-P-1501 line seeded off the file bytes, so different uploads give
stable-but-different numbers and it exercises the identical reconciliation and
serialization code the live path uses.

## Design choices and trade-offs

Async job model over a single synchronous call. `POST /api/upload` returns a
`job_id` immediately and the client polls `GET /api/mto/{job_id}`. The mock
finishes in milliseconds, but Gemini takes a few seconds, and the job model
keeps the request short, gives the UI an honest processing state, and leaves
room for a real queue later. A synchronous `POST /api/extract` is also shipped
for scripts and tests. The cost is a polling loop and an in-memory store, which
is acceptable for a single-instance app.

App Router over Pages Router. The UI is one route with client-side state, so
the App Router's server-component defaults buy little here; the page is marked
`"use client"` and the router choice is mostly convention. Either would work.

Plain CSS over a UI library. A clean grid, not visual
flourish, so the styling is one hand-written stylesheet with CSS variables and
a Swiss grid. No Tailwind, no component kit, nothing to audit or update.

In-memory job store over a database. No persistence requirement for one drawing
per upload. `JobStore` hides a dict behind a lock; swapping it for Redis or
SQLite would not touch the routes.

## Assumptions

- One isometric per upload, one line number per sheet. Multi-page PDFs process
  page one and warn.
- A flanged joint needs one gasket and one bolt set, and there is one flanged
  joint per flange item. This matches the standard convention (2 flanges,
  2 gaskets, 2 bolt sets). A flanged valve is assumed to bolt onto flanges that
  are already counted, so it adds no extra joints.
- Default consumable specs are carbon-steel CL150 (spiral-wound SS316/graphite
  gasket, A193 B7 / A194 2H stud bolts). A real project pulls these from the
  piping material class; here they are sensible defaults for the A1A samples.
- NPS is read as inches; DN (mm) equivalents come from a lookup table, not a
  formula, because there is no single formula across the full size range.
- Standard piping orientation and readable text. The extraction prompt assumes
  a conventional plotted iso, not a rotated scan or a photo at an angle.

## Known limitations

- Extraction accuracy on real, dense drawings is not production-grade. A vision
  model reliably reads the title block and BOM table and gets obvious symbols
  right, but it miscounts on crowded sheets, confuses similar symbols (gate vs
  globe, LR vs SR elbows), and struggles with hand-drawn or rotated text. The
  reconciliation layer catches the consumables and the unit conventions but
  cannot invent a fitting the model never saw.
- Pipe length depends on the model reading and summing dimension callouts,
  which is the weakest link; a wrong or missed dimension changes the metre
  total directly.
- The mock's numbers are a sample, not a reading of your file. The UI says so
  with a banner, and `source` is `"mock"` in the JSON.
- The in-memory store loses jobs on restart and does not scale past one process.

## What I would improve with more time

Reconcile against the drawing's own BOM table with OCR (PaddleOCR or Tesseract)
and treat the vision pass as a cross-check, since most real isos carry a BOM
block that is more reliable than symbol detection. Add a lightweight symbol
detector (a small trained model or classical CV) to produce bounding boxes and
overlay detected symbols on the drawing, which would make per-item confidence
meaningful and reviewable. Move the job store to SQLite or Redis and the
executor to a real task queue so the async model survives a restart and scales.
Add a spec-driven consumable lookup keyed on the piping material class instead
of hard-coded CL150 defaults. Finally, build a small labelled set of real isos
to measure extraction accuracy rather than asserting it.

## Repository layout

```
backend/
  app/
    main.py              FastAPI app, CORS, error handlers
    config.py            env-driven settings
    models/mto.py        Pydantic MTOItem / DrawingMeta / Summary / MTOResult
    routes/              health + mto endpoints
    services/            file validation, job store, pipeline orchestration
    pipeline/            base, mock, gemini, reconciliation, preprocess,
                         prompt, schema, factory
    utils/               NPS units, CSV export
  tests/                 pytest suite
frontend/
  app/
    page.tsx             upload -> poll -> results state machine
    components/          UploadZone, DrawingPreview, MetaPanel,
                         SummaryChips, MTOTable
    lib/                 api client, shared types
    globals.css          Swiss-style stylesheet
samples/                 provided drawing + two synthetic isos + generator
screenshots/             static render of the results screen
```
