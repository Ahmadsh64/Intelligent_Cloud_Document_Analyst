# Architecture

## End-to-end data flow

```mermaid
flowchart TB
  subgraph filesystem [Filesystem]
    inbox[incoming_docs/]
    outbox[output_docs/]
  end

  subgraph n8n [n8n workflow]
    trigger[Watch incoming_docs]
    cmd[Extract Document Text]
    parse[Parse Extraction]
    promptBuilder[Build Gemini Prompt]
    rate[Wait 2s]
    geminiCall[Gemini Analyze]
    parseG[Parse Gemini JSON]
    enrichCall[Metadata API /enrich]
    merge[Merge and Save Files]
    sheetsNode[Append to Sheet]
    gmailNode[Send Email]
    errorLog[Log Error]
  end

  subgraph python [Python services]
    extractor[extract_document.py]
    metaApi[FastAPI Metadata API]
  end

  subgraph google [Google Cloud]
    gemini[Gemini API]
    sheet[Google Sheets]
    gmail[Gmail]
  end

  inbox --> trigger --> cmd
  cmd --> extractor --> cmd
  cmd --> parse --> promptBuilder --> rate --> geminiCall
  geminiCall --> gemini --> geminiCall
  geminiCall --> parseG --> enrichCall
  enrichCall --> metaApi --> enrichCall
  enrichCall --> merge
  merge --> outbox
  merge --> sheetsNode --> sheet
  sheetsNode --> gmailNode --> gmail
  cmd -.error.-> errorLog
  geminiCall -.error.-> errorLog
  enrichCall -.error.-> errorLog
  errorLog --> outbox
```

## Component responsibilities

| Component | Owns | Inputs | Outputs |
|-----------|------|--------|---------|
| `incoming_docs/` | Source of truth for new work | File from user | Path event |
| `extract_document.py` | Turn binary documents into clean text | Filesystem path | JSON on stdout (`filename`, `file_type`, `extracted_text`, etc.) |
| n8n workflow | Orchestration and side-effects | Trigger events | Calls to Gemini/API/Sheets/Gmail and writes to `output_docs/` |
| Gemini API | Document understanding | Prompt + text | Structured JSON (summary, classification, sentiment, entities, action_items, confidence) |
| Metadata API (`/enrich`) | Internal business metadata | Gemini JSON | UUID, department, sensitivity, routing tag, adjusted confidence, timestamp |
| Google Sheets | Cloud results database | One row per document | Persistent, shareable table |
| Gmail | Real-time notifications | Merged record | HTML email to a configured recipient |
| `output_docs/` | Local audit trail | Merged record | `<name>_<id>.json` and `.md` per document, plus `errors.log` |

## Data contracts

### Extractor → n8n (`extract_document.py` stdout)

```json
{
  "filename": "sample_invoice.txt",
  "file_type": "txt",
  "extracted_text": "INVOICE #INV-2026-0142 ...",
  "page_count": 0,
  "image_count": 0,
  "images_base64": [],
  "size_bytes": 1215
}
```

### Gemini → n8n (after `Parse Gemini JSON`)

```json
{
  "summary": "...",
  "classification": "invoice",
  "sentiment": "neutral",
  "entities": {
    "people": ["Jane Doe"],
    "organizations": ["Acme Cloud Services Ltd."],
    "dates": ["2026-05-01", "2026-05-31"],
    "amounts": ["$4,250"]
  },
  "action_items": ["..."],
  "confidence_score": 0.91,
  "filename": "sample_invoice.txt",
  "file_type": "txt"
}
```

### Metadata API `/enrich` response

```json
{
  "document_id": "9c1f...e3",
  "filename": "sample_invoice.txt",
  "classification": "invoice",
  "department": "Finance",
  "sensitivity": "confidential",
  "routing_tag": "auto-approved",
  "confidence_score": 0.91,
  "entity_completeness": 1.0,
  "processed_at": "2026-05-11T17:00:00+00:00",
  "domain_scenario": "business"
}
```

### Final merged record (written to disk and Sheets)

The merged record is the union of the two payloads above plus a
`summary_short` field truncated to 500 characters for the Sheet cell, and an
`action_items_text` comma-joined for the Sheet cell. See
[samples/expected_outputs/sample_invoice.json](../samples/expected_outputs/sample_invoice.json)
for a complete example.

## Failure modes and mitigations

| Failure | Where it surfaces | Mitigation |
|---------|-------------------|------------|
| Gemini rate limit (HTTP 429) | `Gemini Analyze` | `Wait 2s` upstream + 3 retries with 2s backoff |
| Malformed Gemini JSON | `Parse Gemini JSON` | Defensive parser strips code fences; otherwise raises and lands in `Log Error` |
| Metadata API down | `Metadata API /enrich` | 3 retries; on failure, error branch logs to `errors.log` |
| Extractor crash on unsupported file | `Extract Document Text` | Falls back to plain-text read; emits `{"error": ...}` on stderr |
| Google Sheets quota | `Append to Sheet` | n8n surfaces the error; user can re-run from the execution log |
