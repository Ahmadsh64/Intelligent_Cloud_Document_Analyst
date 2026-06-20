# Setup Checklist — Stage 0

This document tracks the one-time manual configuration that must be completed before the pipeline can run end-to-end. Check off each item as you complete it.

## 1. Domain scenario

Pick ONE scenario from the project spec (section 10). All prompts and enrichment logic are tuned to it.

- [ ] Selected scenario: **Business documents** (default — contracts, invoices, purchase orders, vendor agreements)

> To change scenarios, set the `ICDA_DOMAIN` environment variable before starting the metadata API (e.g. `set ICDA_DOMAIN=cybersecurity` on Windows, `export ICDA_DOMAIN=cybersecurity` on macOS/Linux), and adjust the prompt text in the `Build Gemini Prompt` node of `workflows/document_analyst.json`. The default value in `services/metadata_api/main.py` is `business`.

## 2. Google Gemini API key and model

The course spec names `gemini-3-flash`. If your API key returns **model not found**, set the **Gemini Analyze** URL to a model your account supports, for example:

- `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent` (default in this repo)
- `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent`
- `https://generativelanguage.googleapis.com/v1beta/models/gemini-3-flash-preview:generateContent` (when available)

List models: `GET https://generativelanguage.googleapis.com/v1beta/models?key=YOUR_KEY`

1. [ ] Visit https://aistudio.google.com/app/apikey
2. [ ] Sign in and create an API key
3. [ ] In n8n: **Credentials → New → HTTP Header Auth**
   - Name: `Gemini API Key`
   - Header name: `x-goog-api-key`
   - Header value: `<your API key>`
4. [ ] Never commit the key to git. The HTTP Request node references this credential by name.

## 3. Google Sheet (results database)

1. [ ] Create a new Google Sheet, name it `ICDA Results`.
2. [ ] In row 1, paste these column headers exactly (tab-separated, one cell each):

```
document_id	filename	file_type	processed_at	classification	department	sentiment	confidence_score	summary	routing_tag	sensitivity	action_items
```

3. [ ] Note the Spreadsheet ID from the URL (`https://docs.google.com/spreadsheets/d/<SPREADSHEET_ID>/edit`).
4. [ ] In n8n: **Credentials → New → Google Sheets OAuth2 API**, complete the OAuth flow.
5. [ ] In the `Append to Sheet` node of the workflow, paste the Spreadsheet ID and pick sheet `Sheet1`.

## 4. Gmail credential

1. [ ] In n8n: **Credentials → New → Gmail OAuth2 API**, complete the OAuth flow.
2. [ ] Decide the recipient address (your own inbox is fine for grading evidence).
3. [ ] In the `Send Email` node, set `To` to that address.

## 5. n8n runtime

Pick one option:

- [ ] **Windows (recommended for this repo):** from the repo root in PowerShell:
  1. `.\scripts\install-deps.ps1`
  2. `.\scripts\configure-n8n-workflow.ps1` → creates `workflows/document_analyst.local.json`
  3. `.\scripts\start-metadata-api.ps1` (separate terminal)
  4. `.\scripts\start-n8n.ps1` → sets `NODES_EXCLUDE` and `NODE_FUNCTION_ALLOW_BUILTIN`
  5. Import **`document_analyst.local.json`** (not the template with `REPLACE_WITH_...`)
- [ ] **npx (manual):** `npx n8n` — opens http://localhost:5678
- [ ] **Docker:** see the command in [README.md](../README.md#installation). Do **not** use the Windows `Execute Command` + `py` workflow inside Docker unless Python is installed in the container; use `document_analyst_docker_poll.json` instead.

### n8n 2.x — required environment variables (do not skip)

From n8n 2.0 onward, **Local File Trigger** and **Execute Command** are excluded by default, and the **Code** node blocks `fs` unless you allow it. This workflow needs all three.

Set these **before** starting n8n, then restart if n8n was already running:

| Variable | Value | Why |
|----------|-------|-----|
| `NODES_EXCLUDE` | `[]` | Loads `Watch incoming_docs` and `Extract Document Text` |
| `NODE_FUNCTION_ALLOW_BUILTIN` | `fs,path` | Required for **Merge & Save Files** (writes JSON/MD under `output_docs/`). Without it you get `Module 'fs' is disallowed`. The **Log Error** node in the shipped workflow no longer uses `fs`, so the error branch runs without this variable; set it anyway if you re-enable file logging to `errors.log`. |

**Windows PowerShell example:**

```powershell
$env:NODES_EXCLUDE = "[]"
$env:NODE_FUNCTION_ALLOW_BUILTIN = "fs,path"
npx n8n
```

**Docker:** add `-e NODES_EXCLUDE=[]` and `-e NODE_FUNCTION_ALLOW_BUILTIN=fs,path` to your `docker run` (or compose `environment:`). Recreate the container after changing env vars.

Without `NODE_FUNCTION_ALLOW_BUILTIN`, you will see: `Module 'fs' is disallowed`.

## 6. Python microservice

- [ ] `cd services/metadata_api`
- [ ] `pip install -r requirements.txt`
- [ ] `uvicorn main:app --reload --port 8000`
- [ ] Verify: `curl http://localhost:8000/health` returns `{"status":"ok"}`

## 7. Watched folder

- [ ] Confirm `incoming_docs/` exists at the repo root (it does in this template).
- [ ] In the `Local File Trigger` node of the workflow, set the folder path to the absolute path of `incoming_docs/` on your machine.

## 8. Import the workflow

1. [ ] Open n8n.
2. [ ] **Workflows → Import from File** → select `workflows/document_analyst.local.json` (after running `configure-n8n-workflow.ps1`) or `document_analyst.json` if you filled paths by hand.
3. [ ] Confirm **Watch incoming_docs** path and **Extract Document Text** command:
   - Watch: absolute path to `incoming_docs/`
   - Command: `py "…\scripts\extract_document.py" "{{ $json.path }}"` — **not** the folder path
4. [ ] For each node marked with a credential icon, pick the credential you created above.
5. [ ] Save and **Activate** the workflow.

## Smoke test

```powershell
Copy-Item ".\samples\sample_invoice.txt" ".\incoming_docs\final_$(Get-Date -Format 'HHmmss').txt"
```

- [ ] Workflow is **Active** (not only manual Execute).
- [ ] Watch the workflow execute in n8n **Executions**.
- [ ] Expected: a new row in Google Sheet, JSON+MD in `output_docs/`, email received.

## 9. Submission evidence (grading)

- [ ] Add Google Sheet screenshot or share link → `docs/evidence/`
- [ ] Add email screenshot → `docs/evidence/`
- [ ] Read [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md) for the full deliverables map.
