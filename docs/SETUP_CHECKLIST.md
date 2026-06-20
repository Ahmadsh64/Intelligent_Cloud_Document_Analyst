# Setup Checklist — Stage 0

This document tracks the one-time manual configuration that must be completed before the pipeline can run end-to-end. Check off each item as you complete it.

## 1. Domain scenario

Pick ONE scenario from the project spec (section 10). All prompts and enrichment logic are tuned to it.

- [ ] Selected scenario: **Business documents** (default — contracts, invoices, purchase orders, vendor agreements)

> To change scenarios, set the `ICDA_DOMAIN` environment variable before starting the metadata API (e.g. `set ICDA_DOMAIN=cybersecurity` on Windows, `export ICDA_DOMAIN=cybersecurity` on macOS/Linux), and adjust the prompt text in the `Build Gemini Prompt` node of `workflows/document_analyst.json`. The default value in `services/metadata_api/main.py` is `business`.

## 2. Google Gemini API key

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

- [ ] **npx (fastest):** `npx n8n` — opens http://localhost:5678
- [ ] **Docker:** see the command in [README.md](../README.md#installation)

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
2. [ ] **Workflows → Import from File** → select `workflows/document_analyst.json`.
3. [ ] For each node marked with a credential icon, pick the credential you created above.
4. [ ] Save and **Activate** the workflow.

## Smoke test

- [ ] Drop one of the files from `samples/` into `incoming_docs/`.
- [ ] Watch the workflow execute in n8n.
- [ ] Expected: a new row appears in the Google Sheet, a JSON+MD file appears in `output_docs/`, an email arrives.
