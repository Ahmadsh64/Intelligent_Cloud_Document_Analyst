# רשימת הגשה — Intelligent Cloud Document Analyst

מסמך זה ממפה את דרישות המפרט (סעיף 11) למה שכבר מוכן ב-repo ומה **אתה** צריך להוסיף לפני הגשה.

## סטטוס כללי

| רכיב | ב-repo | אצלך (הרצה) |
|------|--------|-------------|
| Pipeline מלא (n8n) | כן | עובד |
| Metadata API | כן | `127.0.0.1:8000` |
| Gemini | `gemini-2.0-flash` (המפרט: gemini-3-flash) | תיעוד למטה |
| Google Sheets | workflow מוכן | צילום מסך / קישור |
| Gmail | workflow מוכן | צילום מסך מייל |

---

## 1. קבצים שכבר מוכנים להגשה (אין צורך לכתוב מחדש)

| דרישה | מיקום |
|--------|--------|
| n8n Workflow JSON | `workflows/document_analyst.json` (תבנית) + `workflows/document_analyst.local.json` (נתיבי Windows) |
| Python Microservice | `services/metadata_api/main.py` — `/health`, `/enrich`, `/categories`, `/sensitivity` |
| Architecture | `docs/ARCHITECTURE.md` |
| README | `README.md` |
| Prompt log | `docs/PROMPT_LOG.md` |
| מסמכי דוגמה (3) | `samples/sample_invoice.txt`, `sample_contract.txt`, `sample_support_ticket.txt` |
| פלט צפוי | `samples/expected_outputs/*.json` |
| פלט אמיתי מהרצה | `output_docs/retry_132238_76538f02.json` (+ `.md`) |

---

## 2. מה **אתה** צריך להוסיף (ראיות — לא ב-git)

צור תיקייה `docs/evidence/` והעלה:

- [ ] **Google Sheets** — צילום מסך של הגיליון עם לפחות שורה אחת (או קישור שיתוף למרצה)
- [ ] **Email** — צילום מסך של מייל ההתראה שהתקבל
- [ ] (אופציונלי) צילום **Executions** ב-n8n של ריצה מוצלחת מקצה לקצה

> אל תעלה API keys או secrets ל-git.

---

## 3. תיעוד החלטות טכניות (למסמך הגשה / README)

העתק לדוח שלך:

1. **מודל Gemini:** המפרט מציין `gemini-3-flash`; ב-API זמין `gemini-2.0-flash` — נבחר לפי שגיאת 404 מ-`ListModels`.
2. **Metadata API URL:** `http://127.0.0.1:8000/enrich` (לא `localhost`) — מונע `ECONNREFUSED ::1` ב-Windows.
3. **n8n:** הרצה ב-`npx` על Windows עם `NODES_EXCLUDE=[]` ו-`NODE_FUNCTION_ALLOW_BUILTIN=fs,path` — לא Docker (נתיבי `C:\` + `py`).
4. **תרחיש:** Business documents (ברירת מחדל `ICDA_DOMAIN=business`).

---

## 4. פקודת בדיקה סופית (smoke test)

```powershell
cd C:\Intelligent_Cloud_Document_Analyst

# טרמינל 1
.\scripts\start-metadata-api.ps1

# טרמינל 2
.\scripts\start-n8n.ps1

# Workflow Active ב-UI, ואז:
Copy-Item ".\samples\sample_invoice.txt" ".\incoming_docs\final_$(Get-Date -Format 'HHmmss').txt"
```

**צפוי:** שורה ב-Sheet + `output_docs\final_*.json` + מייל.

---

## 5. בונוס (אופציונלי לציון)

- [ ] Gemini Vision לתמונות/PDF סרוק
- [ ] Daily digest (workflow נפרד + Cron)
- [ ] התראה מיידית על `sensitivity === confidential`

---

## 6. מיפוי לרובריקה (סעיף 12)

| קריטריון | איפה להראות |
|----------|-------------|
| Gemini (25%) | workflow + `PROMPT_LOG.md` + צילום Gemini node |
| n8n (20%) | `document_analyst.json` + צילום Executions |
| Metadata API (15%) | `services/metadata_api/main.py` |
| Sheets + Email (15%) | `docs/evidence/` |
| תיעוד (10%) | `README.md`, `SETUP_CHECKLIST.md` |
| Prompt (10%) | `docs/PROMPT_LOG.md` |
| יצירתיות (5%) | בונוס למעלה |
