# 🚀 GrowthPilot AI
> **Capture. Score. Follow up. Grow.**

An **AI-Powered Business Growth & Marketing Automation Platform** engineered for Indian small and medium businesses (SMBs) — specifically showcased for **Real Estate** and **Coaching Institutes**.

---

## 1. Problem Statement
Indian SMBs (property consultants, builders, coaching institutes, clinics, local D2C brands) lose **40–60% of high-intent leads** every month because:
- Inquiries arrive scattered across **WhatsApp, Instagram DMs, website forms, calls, and spreadsheets**.
- Sales teams reply hours or days late and spend equal time on cold window-shoppers and ready-to-buy prospects.
- Follow-ups stop after 1 attempt, and creating consistent SEO blogs, regional-language WhatsApp nudges, festival social calendars, and ad campaigns takes hours SMB owners don't have.
- Enterprise CRMs (HubSpot, Salesforce) are expensive, English-only, and over-engineered for a 5-person Indian SMB team.

## 2. Solution Overview
**GrowthPilot AI** unifies CRM lead capture, explainable hybrid ML lead scoring, human-in-the-loop multilingual follow-up automation, RAG-grounded content & campaign creation, and executive analytics inside one lightweight, affordable workspace.

## 3. Key Features
| Module | Capabilities |
| :--- | :--- |
| **0. Guided 60-Sec Demo** | End-to-end interactive walkthrough: **Capture → Score → AI Follow-up → Reply → Won → Live Dashboard Update** in 6 clicks. |
| **1. Intelligent Lead Management** | Searchable table + 5-stage Kanban (`New`, `Contacted`, `Qualified`, `Won`, `Lost`), add/edit/delete, CSV bulk import with normalized email/phone duplicate detection, **Paste-Message LLM extractor**, and activity timeline. |
| **2. AI Lead Scoring** | Configurable rules engine (`backend/scoring_config.json`) + **zero-leakage 5-Fold CV-tuned Random Forest** (`scikit-learn`), blended 0–100 score, `Hot (70+) / Warm (40-69) / Cold (<40)` badges, one-line explainability, Feature Importance chart, Retrain button, and **Call Today** priority list. |
| **3. Automated Follow-up Assistant** | Personalized Email & WhatsApp drafts in **English, Hindi & Hinglish** (`friendly` / `professional` / `urgent`), Hot/Warm/Cold multi-step sequences, **human-in-the-loop approval** (nothing sends unapproved), SMTP + Twilio WhatsApp + Simulated Demo Mode, **APScheduler 3-day no-reply reminders**, and Simulate Reply demo button. |
| **4. Business Profile & RAG** | Persistent Business Profile injected into every AI prompt + PDF/TXT brochure & FAQ upload indexed for factual grounding. |
| **5. AI Content Marketing** | SEO keywords, outline, full draft, meta title/description, LinkedIn/Instagram/WhatsApp rewrites + **Regenerate, Shorten, Make More Persuasive, Save to Library**. |
| **6. 30-Day Social Planner** | Festival-aware 30-day calendar with captions, hashtags, IST posting times & AI image prompts, Calendar/Table views, inline editing, Planned/Posted toggle, and CSV export. |
| **7. Marketing Campaign Generator** | Structured target segments, channel budget split chart, A/B ad copy variants, week-by-week timeline, approximate KPI estimates (with clear disclaimer), and **1-click Follow-up creation** for matching leads. |
| **8. Analytics Dashboard & AI Insights** | 6 KPI cards with period deltas, 6 interactive Plotly charts with date/source/campaign/score filters, **privacy-safe AI Insights** (aggregated metrics only — zero PII), Before-vs-After demo benchmark, and **CSV + PDF summary export**. |

## 4. System Architecture

```mermaid
flowchart LR
    User["SMB Owner / Sales Rep\n(Browser)"] --> UI["Streamlit Multi-Page App\n(Port 8501)\nCached Views + Plotly + Theme"]
    UI -->|REST JSON| API["FastAPI Backend\n(Port 8000)\nPydantic Validation + File Logging"]

    API --> DB[("SQLite + SQLAlchemy\ngrowth_ai.db")]
    API --> ML["Hybrid Lead Scorer\nRules Config + RandomForest\n(joblib, zero stage leakage)"]
    API --> LLM["Unified LLM Service\nGemini / OpenAI + JSON Retry\n+ Demo Fallback Templates"]
    API --> RAG["Optional RAG Engine\npypdf + Vector Index\n(FAISS / NumPy Cosine)"]
    API --> SCHED["APScheduler Background Job\n3-Day No-Reply Scanner"]
    API --> SEND["Human-Approved Sender\nSMTP Email / Twilio WhatsApp\n/ Simulated Demo Mode"]
```

## 5. Tech Stack
- **Backend**: Python 3.13, FastAPI, Uvicorn, SQLAlchemy 2.0, Pydantic v2, APScheduler
- **Database**: SQLite (`growth_ai.db`, zero external DB setup)
- **Frontend**: Streamlit Multi-Page App, Plotly, Pandas
- **AI / LLM**: Google Gemini (`google-genai`) & OpenAI (`openai`) with structured JSON validation, automatic retries & Demo Mode fallbacks
- **ML & RAG**: `scikit-learn` (5-Fold CV RandomForestClassifier, joblib), `pypdf`, `faiss-cpu` (with NumPy cosine fallback)
- **Reporting & Testing**: `fpdf2` (PDF summary export), `pytest` + `httpx`

## 6. Setup & One-Command Run

### Option A — One-Command Launch (Windows PowerShell)
```powershell
.\run.ps1
```
*(Mac/Linux: `chmod +x run.sh && ./run.sh`)*

### Option B — Manual Setup
```powershell
# 1. Create & activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment (optional — Demo Mode works out of the box!)
copy .env.example .env

# 4. Seed 6 months of Indian SMB data & train the Random Forest scorer
python scripts/seed_data.py --reset
python ml/train_lead_scorer.py

# 5. Start FastAPI (Terminal 1) and Streamlit (Terminal 2)
uvicorn backend.main:app --reload
streamlit run frontend/app.py
```

- **Streamlit App**: `http://localhost:8501`
- **FastAPI Interactive Docs**: `http://127.0.0.1:8000/docs`

## 7. Environment Variables (`.env`)
| Variable | Default | Description |
| :--- | :--- | :--- |
| `LLM_PROVIDER` | `gemini` | Active LLM provider: `gemini`, `openai`, or `mock` |
| `GEMINI_API_KEY` | *(empty)* | Google Gemini API key (used when Demo Mode is OFF) |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model name |
| `OPENAI_API_KEY` | *(empty)* | OpenAI API key (used when `LLM_PROVIDER=openai`) |
| `OPENAI_MODEL` | `gpt-4o-mini` | OpenAI model name |
| `DEMO_SEND_MODE` | `true` | Enables Demo Mode (safe fallback AI & simulated Email/WhatsApp sends) |
| `DATABASE_URL` | `sqlite:///./growth_ai.db` | SQLAlchemy database connection string |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASSWORD` | *(empty)* | Optional SMTP credentials for live email sending |
| `TWILIO_ACCOUNT_SID` / `TWILIO_AUTH_TOKEN` / `TWILIO_WHATSAPP_FROM` | *(empty)* | Optional Twilio WhatsApp Sandbox credentials |

## 8. Running Automated Tests
```powershell
.venv\Scripts\python.exe -m pytest -v
```
Tests verify Lead CRUD, CSV duplicate detection, message extraction, AI Lead Scoring bounds (`0–100`) & tier labels (`Hot`/`Warm`/`Cold`), zero stage leakage, human-in-the-loop follow-up approval, Content/Social/Campaign endpoints, Analytics overview, AI Insights, and CSV/PDF exports.

## 9. Screenshots
*(Capture and drop screenshots into `docs/screenshots/` before final pitch deck export)*
- `docs/screenshots/01_home_dashboard.png` — GrowthPilot AI Home & Quick-Start Launchpad
- `docs/screenshots/02_guided_demo.png` — 6-Click Guided Demo Flow (Capture → Won → Dashboard)
- `docs/screenshots/03_kanban_and_ai_extract.png` — Lead Management Kanban & Paste-Message Extraction
- `docs/screenshots/04_ai_lead_scoring.png` — Rules + Random Forest Scoring, Feature Importance & Call Today List
- `docs/screenshots/05_followups_multilingual.png` — Human-in-the-Loop Hinglish/Hindi Follow-ups & 3-Day Alerts
- `docs/screenshots/06_analytics_ai_insights.png` — 6-Month Analytics Dashboard, AI Insights & PDF Export

## 10. Future Scope
- **Native WhatsApp Business Cloud API & Meta Lead Ads Webhooks** for real-time zero-copy lead ingestion.
- **Multi-Tenant SaaS Migration** (PostgreSQL + Redis/Celery workers + role-based sales rep assignments).
- **Voice Note Transcription (Whisper / Gemini Audio)** to auto-extract leads from Hindi/Hinglish voice messages.
- **Automated A/B Ad Publishing** via Meta Marketing API & Google Ads API with closed-loop ROAS attribution.
