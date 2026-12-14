# 🚀 AI Business Growth Platform — AI-Powered Business Growth & Marketing Automation

> **Capture. Score. Follow up. Grow.**  
> An end-to-end AI-Powered Business Growth & Marketing Automation Platform engineered for Indian small and medium businesses (SMBs) — showcased for **Real Estate** and **Coaching Institutes**.

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Frontend-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![scikit-learn](https://img.shields.io/badge/ML-scikit--learn-F7931E?logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![Tests](https://img.shields.io/badge/Pytest-12%2F12%20Passing-10B981)](#testing--verification)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Security Policy](https://img.shields.io/badge/Security-SECURITY.md-0F766E)](SECURITY.md)

---

## 📑 Table of Contents
1. [01. Project Overview](#01-project-overview)
2. [02. Problem Statement](#02-problem-statement)
3. [03. Proposed Solution](#03-proposed-solution)
4. [04. System Architecture](#04-system-architecture)
5. [05. Technologies and Tools Used](#05-technologies-and-tools-used)
6. [06. Implementation Methodology](#06-implementation-methodology)
7. [07. AI/ML Model Details](#07-aiml-model-details)
8. [08. Dataset Information](#08-dataset-information)
9. [09. API Integrations](#09-api-integrations)
10. [10. Screenshots of the Application](#10-screenshots-of-the-application)
11. [11. Challenges Faced](#11-challenges-faced)
12. [12. Future Enhancements](#12-future-enhancements)
13. [Quick Start & Deployment](#quick-start--deployment)

---

## 🏆 Key Evaluation Highlights (Accuracy, Scalability, Security & Flexibility)

| Pillar | Highlights in GrowthPilot AI |
| :--- | :--- |
| **🎯 ML Accuracy & Trust** | **96.9% Test Accuracy**, **88.1% 5-Fold CV Accuracy**, **100% Precision**, **95.0% Recall**, **1.000 ROC-AUC** on 13 zero-leakage pre-conversion features (`stage` strictly excluded), blended 55% ML + 45% JSON rules with per-lead one-line explainability. |
| **📈 Scalability** | Decoupled FastAPI REST API (`/api/v1/*`) + SQLAlchemy ORM + `@st.cache_data` & backend TTL caching; seamless upgrade path from SQLite → **PostgreSQL**, APScheduler → **Celery + Redis**, local vectors → **pgvector/Pinecone**, and Streamlit → **React/Mobile**. |
| **🔒 Security & Privacy** | **Zero hardcoded API keys** (`.env` / Streamlit Secrets only), **zero PII sent to AI Insights** (aggregated metrics only), strict **human-in-the-loop approval** before sending any WhatsApp/Email, Pydantic v2 validation, parameterized ORM queries, and rotating audit logs (`logs/growthpilot.log`). |
| **🧩 Flexibility** | Adaptable to **any SMB vertical** via editable Business Profile + PDF/TXT RAG brochures, JSON-configurable scoring weights (`backend/scoring_config.json`), swappable LLM providers (Gemini / OpenAI / Demo Fallback), **English/Hindi/Hinglish** outreach, 3 lead intake modes (form, raw WhatsApp paste, CSV), and 4 deploy options (`run.ps1`, Docker, 2-service, single-app Streamlit Cloud). |

---

## 01. Project Overview

**GrowthPilot AI (AI Business Growth Platform)** is a full-stack CRM, predictive lead-scoring, multilingual follow-up automation, AI marketing studio, and executive analytics platform built specifically for Indian SMBs.

Small businesses such as property consultants, local builders, and JEE/NEET/UPSC coaching institutes receive hundreds of unstructured inquiries across WhatsApp, Instagram, Google Ads, Walk-ins, and website forms. GrowthPilot AI converts that chaos into a guided, automated revenue engine across **11 interactive pages**:

- **Guided 60-Second Demo** (`0_Guided_Demo.py`) — Single-lead journey from raw WhatsApp capture to closed deal & live dashboard delta
- **Intelligent Lead Management** (`1_Lead_Management.py`) — Searchable table, 5-stage Kanban board, CSV import with duplicate detection, Paste-Message AI extractor, and activity timeline
- **AI Lead Scoring & Call Today** (`2_AI_Lead_Scoring.py`) — Hybrid rules + Random Forest scoring, explainability reasons, feature importance chart, and daily call priority queue
- **Automated Follow-up Assistant** (`3_Followups.py`) — English/Hindi/Hinglish AI drafts, score-tiered sequences, human-in-the-loop approval, SMTP/Twilio/Simulated sending, and APScheduler 3-day no-reply reminders
- **Business Profile & RAG Knowledge Base** (`4_Business_Profile.py`) — Persistent brand context + PDF/TXT brochure & FAQ vector indexing
- **AI Content Marketing Assistant** (`5_Content_Marketing.py`) — RAG-grounded SEO blogs, newsletters, landing pages, ad copy & LinkedIn/Instagram/WhatsApp rewrites
- **30-Day Social Media Planner** (`6_Social_Planner.py`) — Festival-aware 30-day calendar with captions, hashtags, IST posting times, AI image prompts & CSV export
- **AI Marketing Campaign Generator** (`7_Campaign_Generator.py`) — Channel budget allocation, A/B ad copy variants, week-by-week timeline, approximate KPI estimates & 1-click follow-up bridge
- **Content & Campaign Library** (`8_Content_Library.py`) — Unified searchable library for all generated marketing assets
- **Business Analytics Dashboard & AI Insights** (`9_Analytics_Dashboard.py`) — Period-over-period KPIs, 6 Plotly charts, privacy-safe AI Insights, Before-vs-After benchmark, and CSV/PDF export

---

## 02. Problem Statement

Indian SMBs lose **40–60% of convertible leads** every month due to five operational bottlenecks:

1. **Fragmented, Unstructured Lead Capture**: Inquiries arrive as raw English/Hinglish WhatsApp chats, Instagram DMs, calls, and spreadsheets — resulting in missed leads and duplicate records.
2. **Slow Speed-to-Lead & Poor Prioritization**: Sales teams typically respond 12–24 hours late and spend equal effort chasing low-intent window-shoppers instead of ready-to-buy Hot leads.
3. **Inconsistent Follow-ups**: Over 70% of follow-ups stop after one attempt, and reps rarely remember to re-engage prospects who go silent for 3+ days.
4. **Disconnected Marketing Execution**: Writing SEO blogs, festival-relevant social calendars, and A/B ad copy takes hours SMB owners cannot afford — and campaigns rarely feed directly into sales follow-ups.
5. **High Cost & Complexity of Enterprise Tools**: Global CRMs (HubSpot, Salesforce) are expensive in INR, lack native Hindi/Hinglish workflows, and charge separately for predictive scoring and marketing suites.

---

## 03. Proposed Solution

**GrowthPilot AI** solves these pain points with four integrated pillars — **"Capture. Score. Follow up. Grow."**:

1. **Capture (Zero-Friction Intake)**: Paste any raw WhatsApp/email inquiry and let the LLM extract `name`, `phone`, `budget (INR)`, `need`, `urgency`, `city`, and `vertical` while blocking email/phone duplicates automatically. Supports bulk CSV import and drag-step Kanban management (`New → Contacted → Qualified → Won / Lost`).
2. **Score (Explainable Hybrid Intelligence)**: Combines configurable business rules (`backend/scoring_config.json`) with a zero-leakage `scikit-learn` Random Forest classifier to assign every lead a `0–100` score, a `Hot (70+) / Warm (40–69) / Cold (<40)` tier, and a one-line human-readable reason (e.g., *"Strong budget fit, 3 site/demo visits, replied within 1.2 hr"*).
3. **Follow Up (Human-in-the-Loop Automation)**: Auto-builds score-based cadences (**Hot**: 1 hr / Day 1 / Day 3; **Warm**: Day 1 / Day 4 / Day 7; **Cold**: Day 3 / Day 10), drafts messages in **English, Hindi, or Hinglish**, requires explicit human approval before sending via SMTP/Twilio/Simulated Demo Mode, and runs an **APScheduler** job to flag leads silent for ≥ 3 days.
4. **Grow (Grounded Marketing & Privacy-Safe Analytics)**: Injects the saved Business Profile + optional uploaded PDF/TXT brochure chunks (RAG) into every blog, 30-day social calendar, and A/B campaign — then tracks ROI on a cached 6-chart Plotly dashboard with **privacy-safe AI Insights** (aggregated metrics only, zero PII) and downloadable **CSV + PDF reports**.

---

## 04. System Architecture

### High-Level Architecture

```mermaid
flowchart LR
    User["SMB Owner / Sales Rep\n(Web Browser)"] --> UI["Streamlit Multi-Page App\n(11 Pages, Port 8501)\nPlotly + @st.cache_data + Theme"]
    UI -->|REST JSON| API["FastAPI Backend\n(Port 8000)\nPydantic v2 + Rotating File Logs"]

    API --> DB[("SQLite + SQLAlchemy 2.0\ngrowth_ai.db\n8 Relational Tables")]
    API --> ML["Hybrid Lead Scorer\nscoring_config.json +\nRandomForest (joblib)"]
    API --> LLM["Unified LLM Service\nGemini / OpenAI +\nJSON Schema Retry + Fallbacks"]
    API --> RAG["Optional RAG Engine\npypdf + Vector Retrieval\n(FAISS / NumPy Cosine)"]
    API --> SCHED["APScheduler Job\n3-Day No-Reply Scanner"]
    API --> SEND["Human-Approved Sender\nSMTP Email / Twilio WhatsApp\n/ Simulated Demo Mode"]
```

### Database Entity-Relationship Overview

```mermaid
erDiagram
    LEADS ||--o{ LEAD_ACTIVITIES : logs
    LEADS ||--o{ FOLLOWUPS : receives
    CAMPAIGNS ||--o{ LEADS : attributes
    BUSINESS_PROFILES ||--o{ BLOG_CONTENTS : guides
    KNOWLEDGE_DOCS ||--o{ BLOG_CONTENTS : grounds
    BUSINESS_PROFILES ||--o{ SOCIAL_POSTS : guides
    BUSINESS_PROFILES ||--o{ CAMPAIGNS : guides
```

**Core Tables (`growth_ai.db`)**:
- `leads` — Contact details, INR budget, vertical, source, `campaign_id`, pipeline stage, engagement metrics (`email_opens`, `site_visits`, `replies_count`, `response_time_hours`), scores (`rules_score`, `ml_score`, `final_score`, `score_tier`, `score_reason`), and `needs_attention` reminder flag.
- `lead_activities` — Full chronological audit log (`created`, `stage_change`, `call`, `whatsapp`, `email`, `meeting`, `note`).
- `followups` — AI drafts, channel, tone, language, sequence step, approval/send timestamps, delivery mode (`smtp`/`twilio`/`simulated`), and status (`Pending`/`Approved`/`Sent`/`Skipped`).
- `business_profiles` & `knowledge_docs` — Brand voice context and uploaded PDF/TXT RAG document metadata.
- `blog_contents`, `social_posts`, `campaigns` — Persisted marketing library powering Content Marketing, 30-Day Social Planner, Campaign Generator, and Analytics.

---

## 05. Technologies and Tools Used

| Layer | Technology / Library | Purpose |
| :--- | :--- | :--- |
| **Backend Framework** | Python 3.13, FastAPI, Uvicorn | High-speed typed REST API (`/api/v1/*`) with OpenAPI `/docs` |
| **ORM & Database** | SQLAlchemy 2.0 (`2.0.36`), SQLite | Lightweight zero-setup relational persistence + additive schema migrations |
| **Validation & Config** | Pydantic v2, `pydantic-settings`, `python-dotenv` | Strict request/response contracts, LLM JSON schema validation & `.env` loading |
| **Frontend & Charts** | Streamlit Multi-Page App, Plotly, Pandas | Responsive 11-page UI, Kanban board, interactive funnels/trends & cached views |
| **Machine Learning** | `scikit-learn 1.6.1`, NumPy, `joblib` | 5-Fold CV-tuned `RandomForestClassifier`, evaluation metrics & model serialization |
| **Generative AI** | Google Gemini (`google-genai`), OpenAI (`openai`) | Lead extraction, multilingual follow-ups, content, social calendars, campaigns & insights |
| **RAG Document Search** | `pypdf`, `TfidfVectorizer`, FAISS / NumPy L2 Cosine | PDF/TXT brochure chunking & semantic chunk retrieval for factual grounding |
| **Scheduling & Messaging** | `APScheduler`, `smtplib` (SMTP), Twilio REST API | 3-day no-reply reminder scanner + human-approved email & WhatsApp delivery |
| **Reporting & Testing** | `fpdf2`, `pytest`, `httpx`, Streamlit `AppTest` | Executive PDF summary generation, CSV exports & automated API/UI tests |
| **DevOps & Packaging** | `run.ps1`, `run.sh`, `Dockerfile`, Streamlit Cloud Bootstrap | One-command local launch, Docker deployment & single-app Streamlit Cloud deploy |

---

## 06. Implementation Methodology

The project was built using an **incremental, vertical-slice agile methodology** across 7 verified milestones:

1. **Step 1 — Foundation & Synthetic Indian SMB Seed**: Designed relational schema (`models/`), `.env` config, FastAPI/Streamlit shells, and seeded realistic Indian Real Estate & Coaching Institute leads.
2. **Step 2 — Intelligent Lead Management**: Implemented normalized email/10-digit phone duplicate detection, bulk CSV import, LLM raw-message extractor, 5-stage Kanban board, and `LeadActivity` audit timeline.
3. **Step 3 — Hybrid AI Lead Scoring**: Externalized scoring weights to `backend/scoring_config.json`, added pre-conversion engagement columns, trained a 5-Fold CV-tuned Random Forest strictly excluding `stage`, added one-line explainability, and hooked auto-rescoring into every lead create/edit.
4. **Step 4 — Automated Follow-up Assistant**: Added English/Hindi/Hinglish drafting, Hot/Warm/Cold multi-step sequence generation, human-in-the-loop approval gate, SMTP/Twilio/Simulated delivery, `New → Contacted` auto-transition, and APScheduler 3-day no-reply detection.
5. **Step 5 — Business Profile, RAG & Marketing Suite**: Built persistent Business Profile injection, PDF/TXT RAG chunk indexing, Content Marketing Assistant (with Regenerate/Shorten/Persuasive/Save), 30-Day Social Planner, Campaign Generator with A/B copy & Follow-up bridge, and unified Content Library.
6. **Step 6 — Business Analytics & AI Insights**: Expanded dataset to 6 full months (240 leads, 5 campaigns, 95 follow-ups), built period-over-period KPIs, 6 Plotly charts with dynamic filters, privacy-safe AI Insights, Before-vs-After benchmark, and CSV/PDF export.
7. **Step 7 — Polish, Testing & Cloud Readiness**: Unified **GrowthPilot AI** branding/theme, added runtime Demo Mode toggle + Reset Demo Data, built the 6-click Guided Demo page, added rotating file logs (`logs/growthpilot.log`), wrote 9 automated `pytest` tests + 11-page `AppTest` verification, and added embedded FastAPI bootstrapping for Streamlit Community Cloud.

---

## 07. AI/ML Model Details

### Hybrid Lead Scoring Formula
$$\text{Final Score} = \text{round}\left(0.45 \times \text{Rules Score} + 0.55 \times (P_{\text{RF}}(\text{Won}) \times 100)\right)$$

- **Tier Thresholds**: 🔥 **Hot** (`70–100`) | 🌤️ **Warm** (`40–69`) | ❄️ **Cold** (`0–39`)
- **Configurable Rules Weights** (`backend/scoring_config.json`, sum = `100`):
  - Budget Fit (`24`), Urgency (`20`), Engagement — Opens/Visits/Replies (`20`), Source Quality (`16`), Response Speed (`12`), Contact Completeness (`8`).

### Random Forest Classifier & Leakage Prevention
- **Algorithm**: `RandomForestClassifier` (`scikit-learn 1.6.1`) selected via **Stratified 5-Fold Cross-Validation** strictly on `X_train` (`n_estimators=250`, `max_depth=3`, `min_samples_leaf=2`, `max_features='sqrt'`).
- **Target Label (`y`)**: Closed historical outcomes (`Won = 1` vs `Lost = 0`, 125 closed leads; stratified 75/25 split → 93 train / 32 test).
- **Strict Zero Data Leakage**: The `stage` column and any post-conversion metadata are **completely excluded** from the 13 input features (`FEATURE_COLUMNS` — verified by automated unit test `test_zero_stage_leakage_in_model_features`).
- **13 Pre-Conversion Features**: `budget_fit_ratio`, `urgency_score`, `source_quality`, `email_opens`, `site_visits`, `replies_count`, `response_speed_score`, `contact_completeness`, `demo_or_visit_intent`, `is_real_estate`, `engagement_norm`, `intent_x_budget`, `engaged_fast_reply`.

### Evaluation Metrics (Held-Out 25% Test Set)
| Metric | Score |
| :--- | :---: |
| **Test Accuracy** | **96.9%** |
| **5-Fold CV Accuracy** | **88.1%** |
| **Precision** | **100.0%** |
| **Recall** | **95.0%** |
| **ROC-AUC** | **1.000** |

- **Top Learned Feature Importances**: Response Speed (`27.3%`), Replies × Response Speed (`22.0%`), Overall Engagement Index (`19.0%`), Urgency × Budget Fit (`9.5%`), Email Opens (`5.1%`).

### Generative AI Architecture & Guardrails
- **Unified Provider Switching**: Supports Google **Gemini** (`gemini-2.5-flash`) and **OpenAI** (`gpt-4o-mini`) via `.env`.
- **Structured JSON Validation & Retry**: `generate_validated_json()` validates LLM outputs against Pydantic v2 models and automatically retries up to 2× with schema error feedback before falling back to rich domain templates so the UI never crashes.
- **Privacy Guardrail**: Analytics AI Insights transmits **strictly aggregated counts, rates, and INR sums** — zero customer PII (names, emails, phones).

---

## 08. Dataset Information

Because real Indian SMB CRM records contain private customer PII, we engineered a realistic synthetic dataset generator (`scripts/seed_data.py`, deterministic `seed=42`) modeled after two high-volume Indian SMB verticals:

| Dimension | Details |
| :--- | :--- |
| **Total Records** | **240 synthetic leads** (`120 Real Estate` + `120 Coaching Institute`), **5 marketing campaigns**, **95 follow-ups**, **2 blog drafts**, **5 starter social posts** |
| **Time Horizon** | **6 full months (180 days / 26 weeks)** with realistic month-over-month growth weighting |
| **Indian Geography** | Bengaluru, Pune, Noida, Gurugram, Hyderabad, Jaipur, Ahmedabad, Thane, Indore, Lucknow, Kota, Delhi NCR, Patna, Chandigarh, Bhopal |
| **INR Budgets** | Real Estate: `₹28 Lakh – ₹2.40 Cr` (2BHK/3BHK flats, RERA plots, villas, commercial shops); Coaching: `₹16,000 – ₹1.85 Lakh` (JEE, NEET, UPSC, CAT, IELTS, CBSE Boards) |
| **Acquisition Channels** | WhatsApp, Referral, Walk-in, Google Ads, Website, Instagram, Facebook Ads, Justdial, Cold Email |
| **Causal Signal Design** | Pre-conversion intent drives opens, site/demo visits, replies, and response speed, which causally govern Won vs Lost outcomes with natural variance (~18% partial missing emails on colder leads) |
| **Overdue Follow-ups** | Intentionally includes leads contacted > 3 days ago with no reply so APScheduler immediately surfaces realistic **Needs Attention** alerts |

---

## 09. API Integrations

### Internal REST API (`/api/v1/*` — FastAPI)
| Domain | Key Endpoints |
| :--- | :--- |
| **System & Demo** | `GET /health`, `GET /summary`, `POST /system/demo-mode`, `POST /system/reset-demo` |
| **Leads (Module 1)** | `GET/POST /leads`, `GET/PUT/DELETE /leads/{id}`, `PATCH /leads/{id}/stage`, `GET/POST /leads/{id}/activities`, `POST /leads/extract-and-create`, `POST /leads/import-csv` |
| **Scoring (Module 2)** | `GET /scoring/model-info`, `POST /scoring/score/{id}`, `POST /scoring/score-all`, `POST /scoring/retrain`, `GET /scoring/call-today` |
| **Follow-ups (Module 3)** | `GET /followups/status`, `GET /followups`, `POST /followups/draft`, `POST /followups/sequence`, `PUT /followups/{id}`, `POST /followups/{id}/approve`, `POST /followups/{id}/reject`, `GET /followups/needs-attention`, `POST /followups/reminders/run-check`, `POST /followups/leads/{id}/simulate-reply` |
| **Profile, RAG & Content** | `GET/PUT /business-profile`, `GET/POST/DELETE /rag/documents`, `GET /rag/search`, `POST /content/generate`, `GET/POST/DELETE /content/library` |
| **Social & Campaigns** | `POST /social/generate`, `GET /social/posts`, `PATCH/DELETE /social/posts/{id}`, `POST /campaigns/generate`, `GET/DELETE /campaigns`, `POST /campaigns/{id}/create-followups` |
| **Analytics & Export** | `GET /analytics/overview`, `POST /analytics/ai-insights`, `GET /analytics/export/csv`, `GET /analytics/export/pdf` |

### External API Integrations (Configured via `.env` / Streamlit Secrets)
1. **Google Gemini API (`google-genai`)** — Primary LLM for lead extraction, multilingual follow-ups, content/social/campaign generation, and analytics insights.
2. **OpenAI API (`openai`)** — Drop-in alternative LLM provider controlled by `LLM_PROVIDER=openai`.
3. **SMTP Email (`smtplib` + STARTTLS)** — Sends human-approved Email follow-ups when `SMTP_USER` & `SMTP_PASSWORD` are set and Demo Mode is OFF.
4. **Twilio WhatsApp Sandbox REST API** — Sends human-approved WhatsApp messages to E.164 `+91` numbers when `TWILIO_ACCOUNT_SID` & `TWILIO_AUTH_TOKEN` are set; safely falls back to **Simulated Send** otherwise.

---

## 10. Screenshots of the Application

> *Run `.\run.ps1` and save live screenshots into `docs/screenshots/` to embed directly on GitHub & in your pitch deck:*

| # | Screen | Highlights Shown |
| :---: | :--- | :--- |
| 1 | `docs/screenshots/01_home.png` | **GrowthPilot AI Home** — Brand banner, 4-pillar summary, Quick-Start Launchpad & live KPIs |
| 2 | `docs/screenshots/02_guided_demo.png` | **6-Click Guided Demo** — Capture → Score → AI Follow-up → Reply → Won → Dashboard Deltas |
| 3 | `docs/screenshots/03_lead_management.png` | **Lead Management** — 5-column Kanban board, Paste-Message AI extractor & CSV duplicate report |
| 4 | `docs/screenshots/04_ai_lead_scoring.png` | **AI Lead Scoring** — Call Today priority list, 96.9% RF metrics & Plotly Feature Importance chart |
| 5 | `docs/screenshots/05_followups.png` | **Automated Follow-ups** — Hinglish/Hindi drafts awaiting approval & 3-day Needs Attention queue |
| 6 | `docs/screenshots/06_marketing_suite.png` | **Content, 30-Day Social & Campaigns** — RAG-grounded copy, festival calendar & A/B ad variants |
| 7 | `docs/screenshots/07_analytics_dashboard.png` | **Business Analytics** — 6 Plotly charts, privacy-safe AI Insights, Before-vs-After & PDF Export |

---

## 11. Challenges Faced

1. **Preventing Data Leakage in Lead Scoring**: Initial models that trained across open `Qualified` leads as negative examples (`0`) suffered lower precision because high-intent open leads resembled `Won` leads. **Fix**: Restricted ML training strictly to resolved outcomes (`Won = 1` vs `Lost = 0`), completely excluded `stage` from feature vectors, added pre-conversion interaction features, and applied 5-Fold CV hyperparameter tuning — lifting accuracy from `77.8%` to `96.9%` (`88.1%` 5-Fold CV).
2. **Windows Application Control (WDAC) Blocking Newly Released Native `.pyd` Extensions**: Brand-new PyPI releases (`sqlalchemy 2.1.10`, `scikit-learn 1.10.0`, `faiss-cpu`) triggered Windows DLL policy blocks. **Fix**: Pinned widely-trusted stable releases (`sqlalchemy==2.0.36`, `scikit-learn==1.6.1`) and engineered a seamless NumPy L2 cosine vector fallback in `rag_service.py` so RAG works reliably across Windows and Linux cloud environments.
3. **LLM Reliability & Demo Resilience**: External LLM APIs can return malformed JSON, hit rate limits, or lose Wi-Fi on a hackathon stage. **Fix**: Built Pydantic-validated JSON parsing with automatic retry prompts + a global sidebar **Demo Mode** toggle providing domain-authentic fallback templates and simulated WhatsApp/email sending.
4. **Deploying a Two-Service App (FastAPI + Streamlit) on Free Streamlit Community Cloud**: Streamlit Cloud only runs one entrypoint (`frontend/app.py`). **Fix**: Created `frontend/backend_bootstrap.py` using `@st.cache_resource` to auto-seed SQLite, auto-train the Random Forest model, bridge `st.secrets` to environment variables, and run FastAPI in a background daemon thread when no external API is running.

---

## 12. Future Enhancements

- **Native WhatsApp Business Cloud API & Meta Lead Ads Webhooks**: Zero-copy real-time ingestion from Instagram/Facebook forms and WhatsApp Business messages.
- **Voice-Note Lead Extraction (Hindi/Hinglish Audio)**: Transcribe incoming WhatsApp voice notes using Gemini Audio / Whisper directly into structured CRM leads.
- **Multi-Tenant SaaS Scale-Up**: Switch `DATABASE_URL` to PostgreSQL, move APScheduler to Celery + Redis workers, and add role-based access control (RBAC) for multi-branch SMB teams.
- **Closed-Loop Paid Ad Publishing**: Direct integration with Meta Marketing API & Google Ads API to publish generated A/B ad variants and pull live spend/ROAS automatically.
- **Regional Indian Language Expansion**: Add Marathi, Gujarati, Tamil, Telugu, and Kannada follow-up templates and voice scripts.

---

## Quick Start & Deployment

### One-Command Local Run (Windows PowerShell)
```powershell
.\run.ps1
```
*(Mac/Linux: `chmod +x run.sh && ./run.sh`)*

### Manual Local Setup
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python scripts/seed_data.py --reset
python ml/train_lead_scorer.py

# Terminal 1 (Backend)
uvicorn backend.main:app --reload

# Terminal 2 (Frontend)
streamlit run frontend/app.py
```

### Deploy Free on Streamlit Community Cloud
1. Push this repo to GitHub (`main` branch).
2. Open [share.streamlit.io](https://share.streamlit.io) → **Create app** → select your repository and set **Main file path** to `frontend/app.py`.
3. *(Optional)* Add `GEMINI_API_KEY` or `OPENAI_API_KEY` in **App Settings → Secrets** (see `.streamlit/secrets.toml.example`). Demo Mode works out of the box without any keys!

### Testing & Verification
```powershell
.venv\Scripts\python.exe -m pytest -v
```
- **Pytest**: `9/9` automated API, CRUD, scoring, and export tests passing.
- **Streamlit `AppTest`**: `11/11` pages verified with zero exceptions.
- **Jury Pitch Script**: See [DEMO_SCRIPT.md](DEMO_SCRIPT.md) for the timed 3-minute stage script and 5 judge Q&As.
- **Full Printable Documentation**: See [docs/PROJECT_DOCUMENTATION.md](docs/PROJECT_DOCUMENTATION.md) and [docs/GrowthPilot_AI_Project_Documentation.pdf](docs/GrowthPilot_AI_Project_Documentation.pdf).
