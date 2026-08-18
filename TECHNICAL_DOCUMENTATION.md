# Technical documentation

This covers the three things a reviewer needs to check by hand: the exact JSON
schema sent to the vision model, the unit-conversion logic, and the verbatim
system prompt. All three are generated from the same source files the app runs
(`backend/app/pipeline/schema.py`, `backend/app/utils/units.py`,
`backend/app/pipeline/prompts.py`) so they cannot drift from the code.

## Data model

The result is a `MTOResult`: `drawing_meta`, a list of `items`, a `summary`, a
`source` string (`"mock"` or `"gemini"`), and any `warnings`. Each item carries
the standard MTO row fields plus two additions: `confidence` in [0,1] and
`derived`, a boolean flagging rows that reconciliation added rather than the
extractor reading them.

Pydantic enforces the domain invariants at construction time. A `PIPE` item
must use unit `M` and must carry `length_m`; any non-pipe item wrongly given
metres is rejected. `size_nps` is stripped of surrounding whitespace.
`confidence` is bounded. These run on both mock and Gemini output, so an
invalid item can never reach the client.

### Categories, end types, units

- Category: `PIPE`, `FITTING`, `FLANGE`, `VALVE`, `GASKET`, `BOLT`, `SUPPORT`,
  `INSTRUMENT`. The model is only asked for the first four plus supports and
  instruments; `GASKET` and `BOLT` are produced by reconciliation.
- End type: `BW` (butt weld), `SW` (socket weld), `THD` (threaded), `FLGD`
  (flanged), `PE` (plain end), `BE` (bevelled end).
- Unit: `M` (metres, pipe only), `EA`, `NO`, `SET` (bolt and gasket sets).

## JSON schema sent to the LLM

Gemini accepts an OpenAPI-3 subset as `response_schema`. This is the exact
object from `backend/app/pipeline/schema.py`. Two deliberate choices: enums are
given inline so the model sees the allowed values in the schema and the prompt,
and the schema does not include gaskets or bolts at all, because those are
derived downstream rather than asked of the model.

```json
{
  "type": "object",
  "properties": {
    "drawing_meta": {
      "type": "object",
      "properties": {
        "drawing_no": {"type": "string"},
        "revision": {"type": "string"},
        "line_number": {"type": "string"},
        "nps": {"type": "string"},
        "material_class": {"type": "string"},
        "service": {"type": "string"},
        "sheet": {"type": "string"},
        "project": {"type": "string"}
      }
    },
    "items": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "category": {"type": "string", "enum": ["PIPE", "FITTING", "FLANGE", "VALVE", "SUPPORT", "INSTRUMENT"]},
          "description": {"type": "string"},
          "size_nps": {"type": "string"},
          "schedule_rating": {"type": "string"},
          "material_spec": {"type": "string"},
          "end_type": {"type": "string", "enum": ["BW", "SW", "THD", "FLGD", "PE", "BE"]},
          "quantity": {"type": "number"},
          "unit": {"type": "string", "enum": ["M", "EA", "NO", "SET"]},
          "length_m": {"type": "number"},
          "confidence": {"type": "number"},
          "remarks": {"type": "string"}
        },
        "required": ["category", "description", "size_nps", "quantity", "unit"]
      }
    },
    "field_welds": {
      "type": "integer",
      "description": "Count of field welds (FW) marked on the drawing"
    }
  },
  "required": ["drawing_meta", "items"]
}
```

The generation config is `response_mime_type: application/json`,
`response_schema` as above, `temperature: 0.1`, and a 90-second request
timeout. Low temperature because this is extraction, not generation; the same
drawing should give the same take-off.

### Example output (mock pipeline, sample_iso_1.png)

```json
{
  "drawing_meta": {
    "drawing_no": "ISO-1501-01", "revision": "2",
    "line_number": "6\"-P-1501-A1A-IH", "nps": "6\"",
    "material_class": "A1A", "service": "Process"
  },
  "items": [
    {"item_no": 1, "category": "PIPE", "description": "Pipe, Seamless, BE, ASME B36.10M",
     "size_nps": "6\"", "schedule_rating": "SCH 40", "material_spec": "ASTM A106 Gr.B",
     "end_type": "BE", "quantity": 1, "unit": "M", "length_m": 12.26, "derived": false},
    {"item_no": 7, "category": "GASKET", "description": "Gasket, Spiral Wound, SS316 w/ Graphite Filler, ASME B16.20",
     "size_nps": "6\"", "schedule_rating": "CL150", "quantity": 2, "unit": "SET",
     "remarks": "derived: 1 per flanged joint", "derived": true}
  ],
  "summary": {"total_pipe_length_m": 12.26, "fittings": 6, "flanges": 2,
              "valves": 1, "gaskets": 2, "bolt_sets": 2, "field_welds": 3}
}
```

## Unit conversion (NPS to inches and metres)

Two conversions matter: NPS to a decimal inch value, and NPS to DN (mm). The
code lives in `backend/app/utils/units.py`.

NPS is a dimensionless designator, not a literal diameter. For NPS 1/8 through
NPS 12 the number differs from the real outside diameter; from NPS 14 up the
number equals the OD in inches. Because there is no clean formula across the
whole range, DN comes from a lookup table:

```
NPS  1/2   3/4   1   1-1/2   2    3    4    6    8    10   12   14   16   ...
DN   15    20    25  40      50   80   100  150  200  250  300  350  400  ...
```

`nps_to_inches` parses a single size token into a float. It handles whole
numbers (`6"` -> 6.0), simple fractions (`1/2` -> 0.5) and mixed fractions
(`1-1/2` -> 1.5), and returns `None` for anything it cannot parse rather than
raising. `nps_to_dn` returns the DN from the table or `None`.

Reducing items carry two sizes. `split_reducing("6\"x4\"")` returns
`("6", "4")`; a non-reducing size returns `(size, None)`. `normalize_size`
rewrites any size into a consistent inch-mark form, so `6` and `6 x 4` become
`6"` and `6"x4"`. Reconciliation runs `normalize_size` over every item, which
is why the table shows a single canonical size format regardless of how the
extractor wrote it.

Length is handled separately from NPS. The model is asked to sum dimensioned
lengths and report metres directly in `length_m`; drawings dimension in
millimetres, so a run written as `2500` is `2.5 m`. The app does not measure
the drawing (isos are not to scale) and does no pixel-to-length conversion; it
relies on the written dimensions, which is how a human takes off pipe length.

## System prompt (verbatim)

This is the exact string from `backend/app/pipeline/prompts.py`, sent as
Gemini's `system_instruction`.

```
You are a piping material take-off (MTO) extractor. You read a single piping
isometric drawing and return a structured bill of materials. You know ASME
piping conventions (B31.3 design, B16.9 butt-weld fittings, B16.5 flanges,
B16.11 forged fittings, B16.20 gaskets) and standard material grades
(A106 Gr.B pipe, A234 WPB fittings, A105 forged flanges, A312/A182 for
stainless).

Read two things from the drawing:

1. The title block and line number. The line number encodes size, service,
   sequence, material class and insulation, e.g. 6"-P-1501-A1A-IH means NPS 6,
   process service, line 1501, material class A1A, insulation IH. Populate
   drawing_meta from the title block and line number.

2. Every physical component in the pipe run. Emit one item per component
   family with a quantity:
   - PIPE: sum the dimensioned straight lengths, convert to metres, report as
     one PIPE item with unit M and length_m set. quantity is 1.
   - FITTING: elbows (note 90 vs 45, LR vs SR), tees (equal/reducing),
     reducers (concentric/eccentric), caps, couplings, olets. Count them.
   - FLANGE: weld-neck, slip-on, blind, socket-weld. Count them, and record the
     pressure class in schedule_rating (CL150, CL300...).
   - VALVE: gate, globe, check, ball, butterfly. Count them, record class.
   - SUPPORT / INSTRUMENT: only if clearly tagged.

Rules:
- Prefer the drawing's own BOM table if one is present; reconcile it against
  the symbols you see rather than inventing quantities.
- Do NOT emit GASKET or BOLT items. Those are derived downstream from the
  flanged joints. Reporting flanges and valves accurately is what matters.
- Size goes in size_nps as the nominal inch size, e.g. 6" or 6"x4" for
  reducing items. Use the line size when a component has no explicit size.
- schedule_rating is the wall schedule for pipe/fittings (SCH 40, STD, XS) or
  the pressure class for flanges/valves (CL150).
- end_type is one of BW, SW, THD, FLGD, PE, BE.
- Give a per-item confidence in [0,1] reflecting how clearly you could read it.
- If a field is unreadable, omit it rather than guessing. Never fabricate a
  drawing number, revision or material grade you cannot see.
- Count field welds (marked FW) into field_welds.

Return only data that conforms to the provided response schema.
```

## Reconciliation logic

Reconciliation (`backend/app/pipeline/reconciliation.py`) is the deterministic
half of the pipeline and runs on every result:

1. Drop any `GASKET` or `BOLT` rows the extractor volunteered. The app owns
   consumables; a model that guesses `99 gaskets` gets overruled.
2. Normalize each remaining item's size with `normalize_size` and force the
   unit convention (`PIPE` -> `M` with a length; a non-pipe row given metres is
   corrected to `EA`).
3. Group flanges by `(size, pressure class)` and emit one `GASKET` set and one
   `BOLT` set per group, quantity equal to the flange count in that group. Two
   distinct joint keys produce two gasket rows and two bolt rows.
4. Renumber every item sequentially from 1.
5. Recompute the summary from the final item list, so `summary.gaskets` always
   equals the derived gasket count and the totals cannot disagree with the
   table.

`field_welds` is not derivable from the item list, so it is carried from the
extractor's reported count (the mock seeds it; Gemini reads `FW` marks).

## Error handling

- Empty upload or over the size cap: 400 with a message naming the limit and
  the actual size.
- Unsupported type (magic bytes are not PNG/JPG/PDF): 415.
- Unknown `job_id`: 404. CSV requested before the job is done: 409.
- Unreadable drawing (preprocessing cannot decode it): job status `error` with
  a message, or 422 on the synchronous endpoint.
- Gemini timeout, transport error or non-JSON output: `PipelineError`, surfaced
  as job status `error` (async) or 502 (sync). A Gemini that cannot even be
  constructed at startup degrades to the mock rather than crashing the app.
