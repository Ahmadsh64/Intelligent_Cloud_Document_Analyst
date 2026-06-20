# Intelligent Cloud Document Analyst

An end-to-end document intelligence pipeline that watches a folder, extracts
text (and optionally images) from incoming files, analyses them with the
Google Gemini API, enriches the result with internal metadata via a small
Python microservice, appends a row to a Google Sheet, writes JSON and
Markdown reports to disk, and sends a notification email — all orchestrated
in [n8n](https://n8n.io/).

## Architecture

```mermaid
flowchart LR
  user[User drops file]
  trigger[Local File Trigger]
  extract[Python extractor]
  parse[Parse extraction]
  prompt[Build prompt]
  wait[Wait 2s]
  gemini[Gemini API]
  parseG[Parse Gemini JSON]
  enrich[Metadata API /enrich]
  merge[Merge and save files]
  sheets[Google Sheets append]
  mail[Gmail send]
  errors[Error log]

  user --> trigger --> extract --> parse --> prompt --> wait --> gemini --> parseG --> enrich --> merge --> sheets --> mail
  extract -.error.-> errors
  gemini -.error.-> errors
  enrich -.error.-> errors
```

## Repository layout

```
.
├── README.md                          - this file
├── docs/
│   ├── SETUP_CHECKLIST.md             - manual one-time setup steps
│   ├── PROMPT_LOG.md                  - prompt iterations and rationale
│   └── ARCHITECTURE.md                - detailed architecture notes
├── services/
│   └── metadata_api/
│       ├── main.py                    - FastAPI service (enrich/sensitivity/categories/health)
│       ├── requirements.txt
│       └── README.md
├── scripts/
│   ├── extract_document.py            - PDF/DOCX/TXT extractor invoked by n8n
│   └── requirements.txt
├── workflows/
│   └── document_analyst.json          - importable n8n workflow
├── incoming_docs/                     - watched folder (place files here to trigger)
├── output_docs/                       - JSON + MD reports + errors.log
└── samples/                           - sample documents and expected outputs
```

## Prerequisites

- Python 3.10+ (tested on 3.13)
- n8n 1.x or **2.x** (self-hosted via `npx n8n` or Docker). On **n8n 2.x** you must set a few environment variables so this workflow’s **Local File Trigger**, **Execute Command**, and **Code** nodes (`fs` / `path`) are allowed — see [Installation §3](#3-install-and-run-n8n).
- A Google account with Gemini API access, Google Sheets, and Gmail enabled
- A Gemini API key from https://aistudio.google.com/app/apikey

## Installation

### 1. Install the metadata API

```bash
cd services/metadata_api
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Verify:

```bash
curl http://localhost:8000/health
# {"status":"ok","domain":"business"}
```

### 2. Install the extractor dependencies

```bash
pip install -r scripts/requirements.txt
```

### 3. Install and run n8n

This workflow uses **Local File Trigger**, **Execute Command**, and **Code** nodes that call `require('fs')` / `require('path')`. Starting with **n8n 2.0**, those capabilities are **off by default** unless you set environment variables (see [n8n docs — Nodes](https://docs.n8n.io/hosting/configuration/environment-variables/nodes/)).

**Windows (PowerShell) — `npx`:**

```powershell
$env:NODES_EXCLUDE = "[]"
$env:NODE_FUNCTION_ALLOW_BUILTIN = "fs,path"
npx n8n
```

**macOS / Linux — `npx`:**

```bash
export NODES_EXCLUDE='[]'
export NODE_FUNCTION_ALLOW_BUILTIN='fs,path'
npx n8n
```

**Docker** (add `-e` flags; keep your existing `-v` for data and project bind-mounts):

```bash
docker run -it --rm -p 5678:5678 \
  -e NODES_EXCLUDE=[] \
  -e NODE_FUNCTION_ALLOW_BUILTIN=fs,path \
  -v ~/.n8n:/home/node/.n8n \
  n8nio/n8n
```

If you omit `NODE_FUNCTION_ALLOW_BUILTIN`, the **Log Error** and **Merge & Save Files** nodes fail with `Module 'fs' is disallowed`. If you omit `NODES_EXCLUDE=[]`, **Watch incoming_docs** and **Extract Document Text** may show as unknown or not load.

Open http://localhost:5678.

### 4. Complete the manual setup

Follow [docs/SETUP_CHECKLIST.md](docs/SETUP_CHECKLIST.md) to:

- Create a Gemini credential in n8n
- Create the Google Sheet and its OAuth credential
- Create the Gmail OAuth credential
- Run `.\scripts\configure-n8n-workflow.ps1` (Windows) then import
  `workflows/document_analyst.local.json`, **or** import `document_analyst.json` and
  replace `REPLACE_WITH_...` placeholders manually.
- Set credentials and IDs in n8n:
  - `Watch incoming_docs.path` → absolute path to `incoming_docs/`
  - `Extract Document Text` → expression with `py` + `extract_document.py` (see local JSON)
  - `Merge & Save Files` → `outDir = 'C:/.../output_docs'` (single project path, no duplicates)
  - `Metadata API /enrich` → `http://127.0.0.1:8000/enrich`
  - `Gemini Analyze` → `gemini-2.0-flash` if `gemini-3-flash` returns 404
  - `Append to Sheet.documentId` → your Google Sheet ID
  - `Send Email.sendTo` → your recipient email

## Smoke test

1. Activate the workflow in n8n.
2. Copy `samples/sample_invoice.txt` into `incoming_docs/`.
3. Within a few seconds you should see:
   - A new row in your Google Sheet
   - `output_docs/sample_invoice_<id>.json` and `.md`
   - An email in the configured inbox

Expected output for the invoice sample looks like
[samples/expected_outputs/sample_invoice.json](samples/expected_outputs/sample_invoice.json).

## How the pipeline works

| Step | Node | Purpose |
|------|------|---------|
| 1 | `Watch incoming_docs` | Triggers on any new file in the watched folder |
| 2 | `Extract Document Text` | Runs `extract_document.py` as a shell command |
| 3 | `Parse Extraction` | Validates and structures the JSON line |
| 4 | `Build Gemini Prompt` | Constructs the system prompt + document text |
| 5 | `Wait (rate limit)` | 2 second delay to stay under 15 req/min free tier |
| 6 | `Gemini Analyze` | POST to Gemini with `responseMimeType: application/json` |
| 7 | `Parse Gemini JSON` | Defensive JSON parsing with fence stripping |
| 8 | `Metadata API /enrich` | Adds department, sensitivity, routing tag, doc id |
| 9 | `Merge & Save Files` | Combines records and writes `<basename>.json` + `.md` |
| 10 | `Append to Sheet` | One row per processed document |
| 11 | `Send Email` | HTML notification with classification and summary |
| - | `Log Error` | Appends a structured line to `output_docs/errors.log` on any failure |

## Domain scenario

The default scenario is **business documents** (invoices, contracts, POs,
vendor agreements). To switch to a different scenario from the project
spec section 10:

1. Change the prompt text in the `Build Gemini Prompt` node.
2. Set the `ICDA_DOMAIN` env var when launching the metadata API (e.g.
   `ICDA_DOMAIN=cybersecurity uvicorn main:app --port 8000`).
3. Optionally adjust `CATEGORIES`, `DEPARTMENT_MAP`, and `SENSITIVE_KEYWORDS`
   in `services/metadata_api/main.py`.

## Bonus challenges

The codebase is structured so the bonus challenges from the spec are
incremental additions:

- **Gemini Vision** — `extract_document.py --include-images` already produces
  base64 PNGs; add a second `inlineData` part to the Gemini request.
- **Retry on rate limit** — the `Gemini Analyze` node already has retry
  enabled (3 tries, 2s backoff).
- **Daily digest** — add a separate workflow with a Cron trigger that reads
  the Google Sheet and emails a summary.
- **Live dashboard** — Google Sheets has built-in charts; publish them.
- **Sensitivity alerting** — extend `Send Email` body or add an `IF` branch
  that fires a high-priority email when `sensitivity === 'confidential'`.

## Troubleshooting

- **Gemini 404 / model not found** — the spec uses `gemini-3-flash`. If your
  account does not have access yet, update the model name in the
  `Gemini Analyze` URL to the current GA flash model and document it in the
  setup checklist.
- **`Parse Gemini JSON` fails** — Gemini occasionally returns text with
  trailing whitespace or surrounding fences. The Code node strips fences
  defensively; if a new pattern appears, log the raw `text` value and tighten
  the parser.
- **Metadata API connection refused** — confirm `uvicorn` is running on port
  8000 and the n8n process can reach it. If n8n is in Docker, use
  `host.docker.internal:8000` instead of `localhost:8000`.
- **`Module 'fs' is disallowed` in Merge & Save Files** — set
  `NODE_FUNCTION_ALLOW_BUILTIN=fs,path` (or `*`) before starting n8n, then
  restart (see [Installation §3](#3-install-and-run-n8n)). The **Log Error**
  node in the current workflow does not use `fs`; if you still see this on
  **Log Error**, re-import `workflows/document_analyst.json` or paste the
  updated code from the repo.
- **`Unrecognized node type: localFileTrigger` or Execute Command missing** —
  set `NODES_EXCLUDE=[]` (or remove those node types from your exclude list)
  and restart n8n.

## Deliverables checklist

See [docs/SUBMISSION_CHECKLIST.md](docs/SUBMISSION_CHECKLIST.md) for the full submission map (Hebrew).

**Ready-to-submit package:** run `.\scripts\prepare-submission.ps1` → creates `submission/` and `ICDA_Submission.zip`. Add screenshots to `submission/05_evidence_ADD_YOUR_SCREENSHOTS/` before zipping again.

- [x] n8n workflow JSON — [workflows/document_analyst.json](workflows/document_analyst.json)
- [x] Python microservice — [services/metadata_api/](services/metadata_api/)
- [ ] Google Sheets evidence — add screenshot to `docs/evidence/`
- [ ] Email sample — add screenshot to `docs/evidence/`
- [x] Architecture diagram — [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- [x] README — this file
- [x] Sample documents — [samples/](samples/) (3 inputs + expected outputs)
- [x] Prompt log — [docs/PROMPT_LOG.md](docs/PROMPT_LOG.md)
- [x] Processed output sample — [output_docs/retry_132238_76538f02.json](output_docs/retry_132238_76538f02.json)
