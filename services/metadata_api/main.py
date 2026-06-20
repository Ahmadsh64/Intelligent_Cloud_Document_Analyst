"""Metadata enrichment microservice for the Intelligent Cloud Document Analyst.

This FastAPI app sits between Gemini and n8n and adds business-specific
metadata that Gemini does not know about: internal department routing,
sensitivity classification, routing tags, document IDs, and a confidence
adjustment based on entity completeness.

The default `DOMAIN_SCENARIO` is `business` (contracts, invoices, POs,
vendor agreements). Switch it to retarget the enrichment to a different
domain from the project spec section 10.
"""

from __future__ import annotations

import datetime as dt
import os
import uuid
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

DOMAIN_SCENARIO = os.environ.get("ICDA_DOMAIN", "business")

CATEGORIES: list[str] = [
    "invoice",
    "report",
    "contract",
    "ticket",
    "article",
    "other",
]

DEPARTMENT_MAP: dict[str, str] = {
    "invoice": "Finance",
    "contract": "Legal",
    "report": "Management",
    "ticket": "Support",
    "article": "Marketing",
    "other": "General",
}

SENSITIVE_KEYWORDS: set[str] = {
    "ssn",
    "passport",
    "salary",
    "confidential",
    "nda",
    "private",
    "password",
    "secret",
    "medical",
    "diagnosis",
}

MONETARY_HINTS: set[str] = {"$", "€", "₪", "usd", "eur", "ils", "gbp"}


app = FastAPI(
    title="ICDA Metadata API",
    version="1.0.0",
    description=(
        "Enriches Gemini JSON output with internal metadata: department, "
        "sensitivity, routing tags, document_id, and adjusted confidence."
    ),
)


class Entities(BaseModel):
    people: list[str] = Field(default_factory=list)
    organizations: list[str] = Field(default_factory=list)
    dates: list[str] = Field(default_factory=list)
    amounts: list[str] = Field(default_factory=list)


class GeminiResult(BaseModel):
    """Mirrors the structured JSON that the Gemini prompt asks for."""

    summary: str = ""
    classification: str = "other"
    sentiment: str = "neutral"
    entities: Entities = Field(default_factory=Entities)
    action_items: list[str] = Field(default_factory=list)
    confidence_score: float = 0.0
    filename: str | None = None


class SensitivityRequest(BaseModel):
    text: str
    entities: Entities | None = None


def _detect_sensitivity(text: str, entities: Entities | None) -> str:
    """Return public / internal / confidential based on keyword and entity signals."""
    haystack = text.lower()
    if entities is not None:
        haystack += " " + " ".join(
            entities.people + entities.organizations + entities.amounts
        ).lower()

    if any(kw in haystack for kw in SENSITIVE_KEYWORDS):
        return "confidential"
    if entities and entities.amounts:
        if any(hint in haystack for hint in MONETARY_HINTS):
            return "confidential"
    if entities and (entities.people or entities.organizations):
        return "internal"
    return "public"


def _entity_completeness(entities: Entities) -> float:
    """Fraction of the four entity buckets that are non-empty (0.0–1.0)."""
    buckets = [entities.people, entities.organizations, entities.dates, entities.amounts]
    filled = sum(1 for b in buckets if b)
    return filled / len(buckets)


def _routing_tag(confidence: float, sensitivity: str) -> str:
    if sensitivity == "confidential":
        return "escalate"
    if confidence < 0.7:
        return "needs-review"
    return "auto-approved"


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "domain": DOMAIN_SCENARIO}


@app.get("/categories")
def categories() -> dict[str, Any]:
    return {"categories": CATEGORIES, "department_map": DEPARTMENT_MAP}


@app.post("/sensitivity")
def sensitivity(req: SensitivityRequest) -> dict[str, str]:
    level = _detect_sensitivity(req.text or "", req.entities)
    return {"sensitivity": level}


@app.post("/enrich")
def enrich(data: GeminiResult) -> dict[str, Any]:
    classification = data.classification if data.classification in CATEGORIES else "other"
    department = DEPARTMENT_MAP.get(classification, "General")

    completeness = _entity_completeness(data.entities)
    adjusted_confidence = round(
        min(1.0, max(0.0, data.confidence_score * 0.7 + completeness * 0.3)), 3
    )

    haystack = " ".join(
        [data.summary or ""] + (data.action_items or [])
    )
    sensitivity_level = _detect_sensitivity(haystack, data.entities)
    tag = _routing_tag(adjusted_confidence, sensitivity_level)

    return {
        "document_id": str(uuid.uuid4()),
        "filename": data.filename,
        "classification": classification,
        "department": department,
        "sensitivity": sensitivity_level,
        "routing_tag": tag,
        "confidence_score": adjusted_confidence,
        "entity_completeness": round(completeness, 3),
        "processed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "domain_scenario": DOMAIN_SCENARIO,
    }


@app.get("/")
def root() -> dict[str, str]:
    return {
        "name": "ICDA Metadata API",
        "docs": "/docs",
        "health": "/health",
    }
