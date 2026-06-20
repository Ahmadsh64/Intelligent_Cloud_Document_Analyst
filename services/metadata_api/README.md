# Metadata API

A small FastAPI service that enriches Gemini output with internal metadata.

## Run locally

```bash
cd services/metadata_api
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

## Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/health` | Liveness check, returns `{"status":"ok"}` |
| `GET` | `/categories` | Available classifications and department map |
| `POST` | `/sensitivity` | Classify sensitivity from free text |
| `POST` | `/enrich` | Main enrichment endpoint called by n8n |

## Example calls

```bash
curl http://localhost:8000/health

curl -X POST http://localhost:8000/sensitivity \
  -H "Content-Type: application/json" \
  -d '{"text":"Salary review for Q4","entities":{"amounts":["$120,000"]}}'

curl -X POST http://localhost:8000/enrich \
  -H "Content-Type: application/json" \
  -d '{
    "summary":"Vendor invoice for cloud services.",
    "classification":"invoice",
    "sentiment":"neutral",
    "entities":{
      "people":["Jane Doe"],
      "organizations":["Acme Corp"],
      "dates":["2026-05-01"],
      "amounts":["$4,250.00"]
    },
    "action_items":["Approve payment by 2026-05-15"],
    "confidence_score":0.82,
    "filename":"acme-invoice-2026-05.pdf"
  }'
```

## Domain selection

The default domain scenario is `business`. To target a different scenario from
the project spec section 10, set the `ICDA_DOMAIN` environment variable before
launching uvicorn:

```bash
ICDA_DOMAIN=cybersecurity uvicorn main:app --reload --port 8000
```
