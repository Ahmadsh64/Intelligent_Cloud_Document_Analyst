"""Generate realistic expected output JSON files for each sample document.

These represent what `output_docs/<basename>_<id>.json` would look like after
a successful end-to-end run. They are produced by feeding hand-curated
Gemini-style payloads through the live Metadata API and then applying the
same merge logic the n8n `Merge & Save Files` node uses.

Run from the repo root after the metadata API is installed:

    python samples/generate_expected.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
_API_DIR = REPO_ROOT / "services" / "metadata_api"
if str(_API_DIR) not in sys.path:
    sys.path.insert(0, str(_API_DIR))

from fastapi.testclient import TestClient

from main import app  # pyright: ignore[reportMissingImports]

client = TestClient(app)


GEMINI_OUTPUTS: dict[str, dict] = {
    "sample_invoice": {
        "summary": (
            "Invoice #INV-2026-0142 from Acme Cloud Services to Northwind Robotics "
            "for $4,250 covering managed Kubernetes, object storage, and premium "
            "support. Issued 2026-05-01 and due 2026-05-31 under Net 30 terms."
        ),
        "classification": "invoice",
        "sentiment": "neutral",
        "entities": {
            "people": ["Jane Doe", "John Smith"],
            "organizations": ["Acme Cloud Services Ltd.", "Northwind Robotics Inc."],
            "dates": ["2026-05-01", "2026-05-31"],
            "amounts": ["$3,200", "$480", "$570", "$4,250"],
        },
        "action_items": [
            "Approve payment by 2026-05-31",
            "Verify ACH details with billing@acmecloud.example",
        ],
        "confidence_score": 0.93,
        "filename": "sample_invoice.txt",
    },
    "sample_contract": {
        "summary": (
            "Mutual non-disclosure agreement between Northwind Robotics and Acme "
            "Cloud Services, effective 2026-05-05, with a two-year term governing "
            "exchange of confidential information for evaluating a managed cloud "
            "services partnership."
        ),
        "classification": "contract",
        "sentiment": "neutral",
        "entities": {
            "people": ["Jane Doe", "John Smith"],
            "organizations": ["Northwind Robotics Inc.", "Acme Cloud Services Ltd."],
            "dates": ["2026-05-05"],
            "amounts": [],
        },
        "action_items": [
            "Counter-signatures must be returned by procurement",
            "Calendar a renewal review 2028-05-05",
        ],
        "confidence_score": 0.9,
        "filename": "sample_contract.txt",
    },
    "sample_support_ticket": {
        "summary": (
            "High-severity support ticket from Northwind about intermittent 503 "
            "errors on the production Kubernetes cluster prod-eu-west-1. Checkout "
            "success rate dropped to 96.9% with estimated revenue impact of "
            "$8,400, and the reporter requests an executive update."
        ),
        "classification": "ticket",
        "sentiment": "negative",
        "entities": {
            "people": ["Maria Lopez"],
            "organizations": ["Northwind", "Acme"],
            "dates": ["2026-05-09"],
            "amounts": ["$8,400"],
        },
        "action_items": [
            "Investigate ingress controller logs around 06:15 UTC",
            "Confirm correlation with Acme platform maintenance",
            "Provide ETA for full mitigation",
        ],
        "confidence_score": 0.88,
        "filename": "sample_support_ticket.txt",
    },
}


def merge_record(gemini: dict, enrich: dict, file_type: str) -> dict:
    summary = gemini.get("summary", "")
    truncated = summary[:497] + "..." if len(summary) > 500 else summary
    return {
        "document_id": enrich["document_id"],
        "filename": gemini["filename"],
        "file_type": file_type,
        "processed_at": enrich["processed_at"],
        "classification": enrich["classification"],
        "department": enrich["department"],
        "sentiment": gemini["sentiment"],
        "confidence_score": enrich["confidence_score"],
        "summary": summary,
        "summary_short": truncated,
        "routing_tag": enrich["routing_tag"],
        "sensitivity": enrich["sensitivity"],
        "action_items": gemini.get("action_items", []),
        "entities": gemini.get("entities", {}),
        "entity_completeness": enrich["entity_completeness"],
        "domain_scenario": enrich["domain_scenario"],
    }


def run() -> None:
    out_dir = REPO_ROOT / "samples" / "expected_outputs"
    for basename, gemini in GEMINI_OUTPUTS.items():
        resp = client.post("/enrich", json=gemini)
        resp.raise_for_status()
        enrich = resp.json()
        merged = merge_record(gemini, enrich, file_type="txt")
        out_path = out_dir / f"{basename}.json"
        out_path.write_text(json.dumps(merged, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"wrote {out_path.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    run()
