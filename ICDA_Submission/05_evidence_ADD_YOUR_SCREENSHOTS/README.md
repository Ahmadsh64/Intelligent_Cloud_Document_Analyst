# Evidence — צילומי מסך להגשה

הוסף לתיקייה זו (או ל-`submission/05_evidence_ADD_YOUR_SCREENSHOTS/`) לפני שליחה:

## 1. Google Sheets (`google_sheets.png`)

צילום של הגיליון **ICDA Results** עם:

- שורת כותרות: `document_id`, `filename`, `file_type`, `processed_at`, `classification`, `department`, `sentiment`, `confidence_score`, `summary`, `routing_tag`, `sensitivity`, `action_items`
- לפחות **שורת נתונים אחת** (למשל מ-`sample_invoice`)

**אלטרנטיבה:** קובץ `google_sheets_link.txt` עם קישור שיתוף view למרצה.

## 2. Gmail (`gmail_notification.png`)

צילום מייל עם:

- Subject: `[invoice] New document processed: ...`
- Classification, sentiment, department, sensitivity, routing tag, summary, action items

## 3. (מומלץ) n8n Executions (`n8n_execution_success.png`)

ריצה ירוקה: Watch → Extract → … → Send Email.

---

אחרי הוספת הקבצים, הרץ:

```powershell
.\scripts\prepare-submission.ps1
```
