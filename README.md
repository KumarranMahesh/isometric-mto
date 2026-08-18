# Isometric → MTO

Upload one piping isometric drawing (PNG, JPG, or PDF) and get a structured
**Material Take-Off** — a bill of materials with pipe by length, fittings,
flanges and valves by count, and gaskets and bolt sets derived per flanged
joint. Rendered as a table with CSV export.

Next.js frontend, FastAPI backend, a Gemini vision pipeline that falls back to a
clearly-labelled mock when no API key is set — so the whole thing runs with zero
credentials.

> Live at [iso-mto-web.onrender.com](https://iso-mto-web.onrender.com)

<!-- > Want a look first? Open `ui_preview.html` in any browser, or run it locally
> (below). To deploy a public version, see [Deploy](#deploy). -->

## What it does

- **Reads a drawing → writes a take-off.** Title block, line number, fittings,
  flanges, valves, pipe lengths.
- **Two engines, one output shape.** With a `GEMINI_API_KEY` it uses Gemini 2.5
  Flash vision; without one it serves a realistic, labelled mock. Same validation
  and reconciliation runs on both.
- **Domain-correct by construction.** Pipe by length, everything else by count,
  and one gasket + one bolt set derived per flanged joint — enforced in code, not
  left to the model.
- **CSV export**, per-item confidence, and a drawing preview (PDFs included).
- **Works on any device.** Responsive layout; the take-off table becomes stacked
  cards on phones.

## Quick start

Requirements: Python 3.11–3.13, Node 18+.

**Backend**

```bash
cd backend
python -m venv venv
source venv/bin/activate            # Windows: .\venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

API at `http://localhost:8000`, docs at `/docs`. Runs on the mock pipeline out
of the box.

**Frontend** (new terminal)

```bash
cd frontend
npm install
cp .env.local.example .env.local     # points at http://localhost:8000
npm run dev
```

App at `http://localhost:3000`. Upload `samples/field_isometric_sample.pdf` to
try it.

**Live extraction (optional).** Add the SDK and a key:

```bash
pip install -r backend/requirements-gemini.txt
# put GEMINI_API_KEY in backend/.env  (key from aistudio.google.com/apikey)
```

## How it works

```
drawing ─▶ preprocess ─▶ extract ─────────────▶ reconcile ─▶ MTO + CSV
          (PDF→PNG)     (Gemini vision or mock)  (derive consumables,
                                                  enforce conventions,
                                                  recompute totals)
```

The pipeline is **detection + reconciliation**. Detection is whatever the model
reads off the sheet. Reconciliation is deterministic domain logic that runs on
every result: it derives the gaskets and bolt sets that are almost never drawn,
forces the pipe-by-length / count-by-item convention, renumbers, and recomputes
the summary so the totals always match the table. Because the same
reconciliation runs on both engines, switching providers can't change the shape
of the result.

Full JSON schema, the exact system prompt, and the unit logic are in
[`TECHNICAL_DOCUMENTATION.md`](TECHNICAL_DOCUMENTATION.md). Design decisions and
trade-offs are in [`LOGBOOK.md`](LOGBOOK.md).

<!-- ## Deploy

Free, one platform, one click: a [Render](https://render.com) blueprint
(`render.yaml`) stands up both the API and the web app.

1. Push this repo to GitHub.
2. In Render: **New → Blueprint**, pick the repo. It reads `render.yaml` and
   creates both services, wired together.
3. Optional: add `GEMINI_API_KEY` to the API service for live extraction. Without
   it the deployed app runs the mock.

If Render appends a suffix to a service name, update `CORS_ORIGINS` (API) and
`NEXT_PUBLIC_API_BASE` (web) to the real URLs and redeploy.

Prefer Vercel for the frontend? Import the repo with root `frontend` and set
`NEXT_PUBLIC_API_BASE` to your API URL — it auto-detects Next.js. -->

## Configuration

Backend reads `backend/.env` (see `backend/.env.example`):

| Variable | Default | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | *(blank)* | Blank runs the mock; set it for live extraction |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Vision model |
| `MAX_UPLOAD_MB` | `20` | Server-side size cap |
| `CORS_ORIGINS` | `http://localhost:3000` | Allowed frontend origins |

Frontend reads `NEXT_PUBLIC_API_BASE` (see `frontend/.env.local.example`). No
secret ever reaches the browser.

## Tests

```bash
cd backend && pytest
```

Covers model validation, unit conversion, the reconciliation logic, the Gemini
JSON parsing (mocked), and the endpoints.

## Docker

```bash
docker compose up --build
```

Frontend on 3000, backend on 8000.
