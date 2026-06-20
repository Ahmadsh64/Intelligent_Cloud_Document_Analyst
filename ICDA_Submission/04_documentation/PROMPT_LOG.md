# Prompt Log

This log captures the iterations the prompt went through, why each change
was made, and the observed effect on Gemini's structured output. The current
prompt lives in the `Build Gemini Prompt` node of the n8n workflow.

## Iteration 1 — Naive

**Prompt:**

```
Summarize the following document and list its entities.

{{ extracted_text }}
```

**Observed problems:**

- Gemini returned free-form prose, not JSON.
- Entities were inconsistent: sometimes a bullet list, sometimes inline.
- No classification, no sentiment, no confidence — fields we need for the
  Sheet were missing entirely.

## Iteration 2 — Ask for JSON

**Prompt:**

```
Analyze the document and return JSON with fields summary, classification,
sentiment, entities, action_items, confidence_score.

{{ extracted_text }}
```

**Observed problems:**

- About 1 in 5 responses wrapped the JSON in a ```json``` fence. The
  downstream parser had to be hardened (this is now handled by `Parse Gemini
  JSON`).
- `classification` was free-text (`"vendor agreement"`, `"financial doc"`),
  so it could not be mapped to a department by the metadata API.
- `entities` was a flat array in some runs and a nested object in others.

## Iteration 3 — Enumerate allowed values and exact schema

This is the current production prompt:

```
You are a document intelligence assistant for business documents
(contracts, invoices, purchase orders, vendor agreements).
Analyze the following document text and return ONLY a valid JSON object
with these exact fields, no markdown, no commentary:

{
  "summary": "2-3 sentence summary of the document",
  "classification": "one of: [invoice, report, contract, ticket, article, other]",
  "sentiment": "one of: [positive, neutral, negative]",
  "entities": {
    "people": ["list of person names"],
    "organizations": ["list of org names"],
    "dates": ["list of dates mentioned"],
    "amounts": ["list of monetary amounts"]
  },
  "action_items": ["list of recommended actions"],
  "confidence_score": 0.0 to 1.0
}

Document text:
{{ extracted_text }}
```

**Why each change matters:**

- The role line (`You are a document intelligence assistant for business
  documents ...`) anchors the model in the chosen domain scenario. When the
  student switches scenarios, only this line needs to change.
- `return ONLY a valid JSON object, no markdown, no commentary` reliably
  removes prose wrapping. Combined with `responseMimeType: application/json`
  in `generationConfig`, fenced output is now extremely rare.
- Enumerating `classification` values constrains the output to the same six
  labels that the metadata API knows how to route. Any unknown value falls
  back to `other` in the API.
- The nested `entities` object guarantees the downstream code can do
  `entities.amounts` without conditional shape handling.
- Asking for `confidence_score: 0.0 to 1.0` produces a value the
  metadata API can blend with `entity_completeness` to produce its adjusted
  score.

## Iteration 4 — Defensive parser, not more prompt

Rather than over-specifying the prompt, the workflow's `Parse Gemini JSON`
Code node now:

- Strips ```` ``` ```` and ```` ```json ```` fences if present.
- Backfills missing entity buckets so the contract with the metadata API
  stays stable.
- Coerces `confidence_score` to a number, defaulting to `0.5` if absent.

This separation is deliberate: prompt changes are expensive to validate, code
changes are cheap. We push robustness into the parser whenever possible.

## Side-by-side: before vs after

Input: `samples/sample_invoice.txt` (Acme/Northwind invoice).

### Iteration 1 output (free-form)

```
This document is an invoice from Acme Cloud Services Ltd. to Northwind
Robotics Inc. for cloud services totalling $4,250. Key entities include
Acme, Northwind, Jane Doe and John Smith. The invoice is due 2026-05-31.
```

Unusable for the Sheet: no fields to map, no sentiment, no confidence.

### Iteration 3 output (structured)

```json
{
  "summary": "Invoice #INV-2026-0142 from Acme Cloud Services to Northwind Robotics for $4,250 covering managed Kubernetes, object storage, and premium support. Issued 2026-05-01 and due 2026-05-31 under Net 30 terms.",
  "classification": "invoice",
  "sentiment": "neutral",
  "entities": {
    "people": ["Jane Doe", "John Smith"],
    "organizations": ["Acme Cloud Services Ltd.", "Northwind Robotics Inc."],
    "dates": ["2026-05-01", "2026-05-31"],
    "amounts": ["$3,200", "$480", "$570", "$4,250"]
  },
  "action_items": [
    "Approve payment by 2026-05-31",
    "Verify ACH details with billing@acmecloud.example"
  ],
  "confidence_score": 0.93
}
```

Every field maps directly to a Sheet column or a metadata enrichment input.

## Production runtime notes (May 2026)

These are workflow/configuration choices, not prompt iterations:

| Setting | Spec | Used in this project | Reason |
|---------|------|----------------------|--------|
| Gemini model | `gemini-3-flash` | `gemini-2.0-flash` | API returned 404 model not found |
| Metadata URL | `localhost:8000` | `127.0.0.1:8000` | Avoids IPv6 `::1` connection refused on Windows |
| Rate limit wait | 2s | 10s + 45s retry backoff | Free-tier quota / 429 errors during testing |
