# Intelligent Cloud Document Analyst — חבילת הגשה

**סטודנט:** _שם מלא_  
**תאריך:** 2026-05-16  
**תרחיש:** Business documents (`ICDA_DOMAIN=business`)

---

## מפת deliverables (סעיף 11 במפרט)

| # | Deliverable | קובץ/תיקייה בחבילה זו | סטטוס |
|---|-------------|------------------------|--------|
| 1 | n8n Workflow JSON | `01_n8n_workflow/document_analyst.json` | מוכן |
| 2 | Python Microservice | `02_python_microservice/` | מוכן (~178 שורות) |
| 3 | Google Sheets Evidence | `05_evidence_ADD_YOUR_SCREENSHOTS/` | **הוסף צילום/קישור** |
| 4 | Email Sample | `05_evidence_ADD_YOUR_SCREENSHOTS/` | **הוסף צילום** |
| 5 | Architecture Diagram | `04_documentation/ARCHITECTURE.md` | מוכן (Mermaid) |
| 6 | README | `04_documentation/README.md` | מוכן |
| 7 | Sample Documents | `03_sample_documents/input/` + `output_json/` | מוכן (3 קבצים) |
| 8 | Prompt Log | `04_documentation/PROMPT_LOG.md` | מוכן |

---

## מיפוי nodes ב-workflow (דרישת המפרט)

| דרישה במפרט | Node ב-workflow |
|-------------|-----------------|
| Read/Write Files from Disk | `Watch incoming_docs` (trigger) + `Merge & Save Files` (כתיבה ל-`output_docs/`) |
| Function / Execute Command | `Extract Document Text` → `scripts/extract_document.py` |
| HTTP Request → Gemini | `Gemini Analyze` |
| HTTP Request → Metadata API | `Metadata API /enrich` |
| Google Sheets Append | `Append to Sheet` |
| Gmail Send | `Send Email` |
| Output JSON | `Merge & Save Files` → `output_docs/*.json` |

---

## דוגמאות — קלט ופלט

### קלט (`03_sample_documents/input/`)

- `sample_invoice.txt`
- `sample_contract.txt`
- `sample_support_ticket.txt`

### פלט JSON (`03_sample_documents/output_json/`)

| קובץ | מקור |
|------|------|
| `sample_invoice_processed.json` | הרצת pipeline מלאה אמיתית (n8n, 2026-05-16) |
| `sample_contract_processed.json` | פלט מלא (תבנית מאומתת) |
| `sample_support_ticket_processed.json` | פלט מלא (תבנית מאומתת) |

---

## Endpoints — Metadata API

| Method | Path | תיאור |
|--------|------|--------|
| GET | `/health` | `{"status":"ok","domain":"business"}` |
| GET | `/categories` | רשימת קטגוריות + department map |
| POST | `/sensitivity` | סיווג public / internal / confidential |
| POST | `/enrich` | enrichment מלא אחרי Gemini |

---

## החלטות טכניות (למרצה)

| נושא | מפרט | יישום |
|------|------|--------|
| מודל Gemini | gemini-3-flash | **gemini-2.0-flash** (404 על 3-flash) |
| Metadata URL | localhost | **127.0.0.1:8000** (IPv6 ב-Windows) |
| n8n | Docker / local | **Windows npx** + `NODES_EXCLUDE=[]`, `NODE_FUNCTION_ALLOW_BUILTIN=fs,path` |

---

## Bonus challenges

לא הושלמו במסגרת הגשה זו:

- [ ] Gemini Vision  
- [ ] Daily Email Digest  
- [ ] Live Dashboard  
- [x] Retry logic (Gemini Analyze — 5 retries, 45s backoff; Wait 10s)  
- [ ] Semantic Search / Multi-model Compare  

---

## לפני שליחה

1. הוסף ל-`05_evidence_ADD_YOUR_SCREENSHOTS/`:
   - `google_sheets.png` או `google_sheets_link.txt`
   - `gmail_notification.png`
2. הרץ `scripts\prepare-submission.ps1` מחדש ליצירת `ICDA_Submission.zip`
3. שלח ZIP או את תיקיית `submission/` לפי הוראות הקורס

**אל תכלול API keys ב-ZIP.**
