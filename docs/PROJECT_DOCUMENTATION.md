# GrowthPilot AI (AI Business Growth Platform) — Complete Project Documentation

**Tagline:** *Capture. Score. Follow up. Grow.*  
**Target Domain:** Indian Small & Medium Businesses (Real Estate & Coaching Institutes)  
**Architecture:** Python FastAPI + SQLAlchemy (SQLite) + Streamlit Multi-Page App + scikit-learn + Gemini/OpenAI + APScheduler + RAG

---

## Executive Highlights: Accuracy, Scalability, Security & Flexibility
- **Accuracy**: `96.9%` held-out test accuracy (`88.1%` 5-Fold CV accuracy, `100.0%` precision, `95.0%` recall, `1.000` ROC-AUC) on 13 strictly pre-conversion features with zero stage leakage, blended 55% ML + 45% configurable rules with one-line explainability.
- **Scalability**: Decoupled FastAPI REST (`/api/v1/*`) + SQLAlchemy ORM + cached analytics; swap `DATABASE_URL` to PostgreSQL, APScheduler to Celery+Redis, and local vectors to `pgvector`/Pinecone with minimal code changes.
- **Security & Privacy**: Zero hardcoded secrets (`.env` / Streamlit Secrets only), zero PII sent to Analytics AI Insights (aggregated stats only), mandatory human-in-the-loop approval before sending messages, Pydantic v2 validation, and rotating logs (`logs/growthpilot.log`).
- **Flexibility**: Works for any SMB vertical via Business Profile + PDF/TXT RAG, JSON-editable scoring weights (`backend/scoring_config.json`), swappable Gemini/OpenAI/Demo LLMs, English/Hindi/Hinglish tones, CSV/PDF exports, and 1-command local, Docker, or Streamlit Cloud deployment.

---

## 01. Project Overview
GrowthPilot AI is an end-to-end **AI-Powered Business Growth & Marketing Automation Platform** designed to help Indian SMBs capture unstructured customer inquiries, prioritize high-intent prospects using explainable Machine Learning, automate human-approved multilingual follow-ups, generate brand-consistent marketing assets (blogs, 30-day social calendars, and A/B ad campaigns), and track revenue performance with privacy-safe AI insights.

The platform ships with **11 interactive Streamlit screens** backed by **35+ typed FastAPI REST endpoints**, a pre-seeded **6-month Indian SMB dataset (240 leads, 5 campaigns, 95 follow-ups)**, an interactive **6-click Guided Demo**, a **Demo Mode toggle** for offline/zero-key resilience, and a **9-test automated Pytest suite**.

---

## 02. Problem Statement
Small and medium businesses across India—such as real estate brokers, developers, and JEE/NEET/UPSC coaching institutes—operate with lean 2–10 person teams and suffer from severe lead leakage:
1. **Unstructured Lead Chaos**: Customer inquiries arrive via raw WhatsApp chats, Instagram DMs, Walk-ins, Justdial, and website forms in mixed English/Hinglish, leading to manual copy-paste errors and duplicate records.
2. **Slow Response & Unprioritized Calling**: Average SMB response times exceed 12–18 hours. Sales reps treat cold window-shoppers and ready-to-buy prospects identically.
3. **Dropped Follow-ups**: Over 70% of prospects are never contacted again after the first call or brochure send, and silent leads slip through the cracks.
4. **Disconnected Marketing**: Writing SEO blogs, planning festival-aligned social calendars, and designing A/B ad creatives takes hours SMB owners lack—and marketing tools rarely connect to sales follow-ups.
5. **Enterprise CRM Mismatch**: Existing platforms (HubSpot, Salesforce, Zoho Enterprise) are costly, English-centric, and lock AI scoring and marketing automation behind expensive tiers.

---

## 03. Proposed Solution
GrowthPilot AI unifies sales CRM, explainable ML, and generative marketing into one affordable workflow:
- **Intelligent Lead Management**: Paste any raw WhatsApp/email inquiry to auto-extract `name`, `phone`, `budget (INR)`, `need`, `urgency`, `city`, and `vertical`; bulk CSV import with automatic email & 10-digit phone duplicate detection; 5-stage Kanban board (`New`, `Contacted`, `Qualified`, `Won`, `Lost`); and chronological activity/note logging.
- **Hybrid AI Lead Scoring**: Combines transparent business rules (`backend/scoring_config.json`) with a zero-leakage Random Forest model (`scikit-learn`) to produce a `0–100` score, `Hot (70+) / Warm (40–69) / Cold (<40)` tier, one-line explanation, Feature Importance chart, one-click model retraining, and a sorted **Call Today** priority list.
- **Human-in-the-Loop Follow-up Assistant**: Drafts personalized Email/WhatsApp messages in **English, Hindi, and Hinglish** (`friendly`, `professional`, `urgent`), auto-generates score-tiered sequences (**Hot**: 1h/D1/D3, **Warm**: D1/D4/D7, **Cold**: D3/D10), enforces human edit & approval before sending (SMTP, Twilio WhatsApp, or Simulated Demo Mode), auto-moves leads `New → Contacted` on first send, and runs **APScheduler** every 15 minutes to flag leads silent for 3+ days.
- **Grounded Marketing Studio (Business Profile + Optional RAG)**: Persists the Business Profile into every prompt, supports PDF/TXT brochure & FAQ upload (RAG) for factual accuracy, and generates SEO content assets (with LinkedIn/Instagram/WhatsApp rewrites + Regenerate/Shorten/Persuasive buttons), 30-day festival social calendars (Calendar/Table view + CSV export), and structured A/B marketing campaigns linked directly to the Follow-up queue.
- **Executive Analytics & AI Insights**: Cached 6-chart Plotly dashboard with period-over-period KPIs, date/source/campaign/score filters, privacy-safe AI Insights (aggregated metrics only—zero PII), a clearly labelled Before-vs-After demo benchmark, and one-click **CSV + PDF executive report downloads**.

---

## 04. System Architecture
The platform follows a clean, decoupled 3-tier architecture:
1. **Presentation Layer (`frontend/`)**: Streamlit Multi-Page App (`app.py` + `pages/0_Guided_Demo.py` through `9_Analytics_Dashboard.py`), shared theme/sidebar (`ui_theme.py`), typed HTTP client (`api_client.py`), and an automatic embedded FastAPI launcher (`backend_bootstrap.py`) for single-app Streamlit Community Cloud deployment.
2. **Application & Intelligence Layer (`backend/` & `ml/`)**:
   - **FastAPI Routers**: `leads.py`, `scoring.py`, `followups.py`, `content.py`, `campaigns.py`, `analytics.py`, plus system controls in `main.py`.
   - **Services**: `llm_service.py` (Gemini/OpenAI + Pydantic JSON validation + retry + fallbacks), `scoring_service.py` (Rules + Random Forest + explainability), `followup_service.py` (multilingual drafting, sequences, SMTP/Twilio/Simulated sender, APScheduler), `rag_service.py` (PDF/TXT chunking + vector search), `marketing_service.py`, and `analytics_service.py` (cached aggregations + `fpdf2` PDF reports).
   - **Observability**: Rotating file logging (`logs/growthpilot.log`) and global FastAPI exception handling.
3. **Persistence Layer (`growth_ai.db` + `ml/artifacts/`)**:
   - 8 SQLAlchemy tables: `leads`, `lead_activities`, `followups`, `business_profiles`, `knowledge_docs`, `blog_contents`, `social_posts`, `campaigns`.
   - Persisted ML artifacts (`lead_rf_model.joblib`, `model_metrics.json`) and RAG vector index (`ml/artifacts/rag_index/`).

---

## 05. Technologies and Tools Used
- **Language & Runtime**: Python 3.13 (compatible with Python 3.11+)
- **Backend API**: FastAPI, Uvicorn, Pydantic v2, `pydantic-settings`, `python-dotenv`, `python-multipart`
- **Database & ORM**: SQLite, SQLAlchemy 2.0 (`2.0.36`) with additive schema migrations
- **Frontend & Visualization**: Streamlit, Plotly, Pandas
- **Machine Learning**: `scikit-learn 1.6.1`, NumPy, `joblib`
- **Generative AI & RAG**: Google Gemini (`google-genai`), OpenAI (`openai`), `pypdf`, `TfidfVectorizer` + FAISS / NumPy L2 cosine retrieval
- **Automation & Communication**: APScheduler, Python `smtplib` (SMTP), Twilio WhatsApp Sandbox REST API
- **Export & Quality Assurance**: `fpdf2` (PDF summary generation), `pytest`, `httpx`, Streamlit `AppTest`
- **Packaging & Deployment**: PowerShell (`run.ps1`), Bash (`run.sh`), `Dockerfile`, Streamlit Community Cloud

---

## 06. Implementation Methodology
The system was engineered iteratively in 7 tested vertical slices:
- **Phase 1 (Core Schema & Seed)**: Established SQLAlchemy ORM models, config loader, and synthetic Indian SMB generator.
- **Phase 2 (Lead Management)**: Built CRUD APIs, normalized duplicate checks, CSV import, paste-message AI extraction, Kanban UI, and activity logging.
- **Phase 3 (AI Lead Scoring)**: Built externalized rules config, leakage-free feature engineering, 5-Fold CV Random Forest training, explainability reasons, and auto-rescore triggers.
- **Phase 4 (Follow-up Automation)**: Implemented English/Hindi/Hinglish drafting, Hot/Warm/Cold cadences, human approval workflow, SMTP/Twilio/Simulated sending, and APScheduler 3-day reminders.
- **Phase 5 (Marketing Suite & RAG)**: Added Business Profile context injection, PDF/TXT RAG chunk indexing, validated JSON retries, Content Assistant, 30-Day Social Planner, Campaign Generator, and Library.
- **Phase 6 (Analytics & Exports)**: Expanded seed data to 6 months, implemented cached analytics aggregations, 6 Plotly charts, privacy-safe AI Insights, and CSV/PDF reporting.
- **Phase 7 (Polish, Testing & Deployment)**: Unified GrowthPilot AI branding, added Demo Mode & Reset Demo Data, built Guided 6-Click Demo, added rotating file logs, verified 9/9 pytest & 11/11 Streamlit pages, and added Streamlit Cloud embedded bootstrapper.

---

## 07. AI/ML Model Details
- **Hybrid Scoring Architecture**: `final_score = round(0.45 * rules_score + 0.55 * ml_probability * 100)`.
- **Rules Engine (`backend/scoring_config.json`)**: Transparent 100-point rubric across Budget Fit (24), Urgency (20), Engagement (20), Source Quality (16), Response Speed (12), and Contact Completeness (8).
- **Machine Learning Model**: `RandomForestClassifier` trained on resolved historical outcomes (`Won = 1` vs `Lost = 0`) using **13 strictly pre-conversion features** (budget fit ratio, urgency, source quality, email opens, site/demo visits, replies count, response speed score, contact completeness, demo/visit message intent, vertical, engagement index, urgency × budget fit, replies × response speed).
- **Zero Data Leakage**: `stage` is never passed as a feature; verified automatically in `tests/test_lead_scoring.py`.
- **Cross-Validation & Held-Out Metrics (125 closed leads — 93 train / 32 test)**:
  - **Test Accuracy**: `96.9%` | **5-Fold CV Accuracy**: `88.1%` | **Precision**: `100.0%` | **Recall**: `95.0%` | **ROC-AUC**: `1.000`.
- **Explainability**: Every lead displays a tailored one-line reason based on top contributing factors plus a global Plotly Feature Importance chart and per-lead rules breakdown.
- **LLM Structured Generation**: Every generative module validates JSON output against Pydantic v2 schemas, retries up to 2× on schema failure, and falls back gracefully when offline or in Demo Mode.

---

## 08. Dataset Information
- **Scope**: 240 realistic synthetic Indian SMB leads (`120 Real Estate` + `120 Coaching Institute`) spanning **6 months (180 days / 26 weeks)**, attributed across **5 marketing campaigns** and accompanied by **95 follow-up records**, **2 blog drafts**, and **5 starter social posts**.
- **Realism**: Uses authentic Indian cities (Pune, Bengaluru, Kota, Delhi NCR, Noida, Gurugram, Hyderabad, Jaipur, Ahmedabad, Thane, Indore, Lucknow, Patna, Chandigarh, Bhopal), `+91` phone formats, vertical-realistic INR budgets (`₹28L–₹2.4Cr` Real Estate; `₹16K–₹1.85L` Coaching), Hinglish/English raw inquiry messages, realistic partial contact info (~18% missing email on colder leads), and 3+ day un-replied leads for reminder testing.
- **Reproducibility**: Deterministic `seed=42` via `python scripts/seed_data.py --reset` or the sidebar **Reset Demo Data** button.

---

## 09. API Integrations
- **Internal FastAPI REST Suite**: 35+ versioned endpoints under `/api/v1/` (documented interactively at `/docs`) covering System/Demo, Leads, Scoring, Follow-ups, Business Profile, RAG Documents, Content, Social Planner, Campaigns, and Analytics/Exports.
- **Google Gemini API (`google-genai`)** & **OpenAI API (`openai`)**: Configurable via `.env` or Streamlit Secrets (`LLM_PROVIDER`, `GEMINI_API_KEY`, `OPENAI_API_KEY`).
- **SMTP Email (`smtplib`)**: TLS-encrypted live email delivery for approved drafts when credentials are configured and Demo Mode is OFF.
- **Twilio WhatsApp Sandbox REST API**: Live WhatsApp delivery for approved drafts with automatic E.164 `+91` phone formatting and clean fallback to Simulated Send.

---

## 10. Screenshots of the Application
Capture the following 7 key views when running `.\run.ps1` (or your live Streamlit Cloud URL):
1. **Home & Quick-Start Launchpad** (`frontend/app.py`) — Brand hero, 4-step workflow, live KPIs, and sidebar Demo Mode toggle.
2. **6-Click Guided Demo** (`0_Guided_Demo.py`) — End-to-end single-lead Capture → Score → Follow-up → Reply → Won → Dashboard Delta flow.
3. **Intelligent Lead Management** (`1_Lead_Management.py`) — 5-stage Kanban board, Paste-Message AI extractor, and CSV duplicate detection report.
4. **AI Lead Scoring & Call Today** (`2_AI_Lead_Scoring.py`) — Ranked Call Today queue, 96.9% RF metrics, and Feature Importance bar chart.
5. **Automated Follow-ups** (`3_Followups.py`) — Multilingual Hinglish/Hindi drafts awaiting human approval and APScheduler 3-day Needs Attention queue.
6. **Marketing Studio** (`4_Business_Profile.py` – `7_Campaign_Generator.py`) — RAG brochure upload, SEO draft + rewrites, 30-day festival calendar, and A/B ad campaign budget chart.
7. **Business Analytics & AI Insights** (`9_Analytics_Dashboard.py`) — 6 Plotly charts, privacy-safe AI Insights cards, Before-vs-After panel, and CSV/PDF download buttons.

---

## 11. Challenges Faced
1. **Avoiding ML Data Leakage & Cold-Start Overfitting**: Resolved by training strictly on resolved `Won`/`Lost` outcomes, excluding `stage` from features, adding pre-conversion interaction features, and tuning via 5-Fold CV while blending 45% configurable business rules for Day-1 reliability.
2. **Windows Application Control DLL Restrictions**: Resolved by pinning stable, widely-trusted wheels (`sqlalchemy==2.0.36`, `scikit-learn==1.6.1`) and implementing an automatic NumPy L2 cosine vector fallback when native `faiss-cpu` DLLs are blocked.
3. **LLM JSON Drift & Live Demo Network Risk**: Resolved via Pydantic schema validation + automatic retry loop (`generate_validated_json`) and a one-click global **Demo Mode** toggle guaranteeing sub-second fallback responses and simulated sends.
4. **Single-Service Cloud Deployment of FastAPI + Streamlit**: Resolved via `frontend/backend_bootstrap.py`, which detects missing localhost FastAPI, auto-seeds & trains on first boot, syncs Streamlit Secrets, and runs Uvicorn in a clean daemon thread.

---

## 12. Future Enhancements
1. **Official WhatsApp Business Cloud API & Meta Lead Ads Webhooks** for real-time automatic lead capture.
2. **Hindi/Hinglish Voice-Note Ingestion** using multimodal audio transcription to extract leads from spoken inquiries.
3. **PostgreSQL + Celery/Redis Multi-Tenant Architecture** supporting multi-branch teams, role permissions, and high-throughput campaigns.
4. **Direct Ad Platform Publishing** (Meta & Google Ads APIs) with live spend sync and automated A/B winner scaling.
5. **Expanded Indian Regional Languages** (Marathi, Gujarati, Tamil, Telugu, Kannada) across follow-ups and social calendars.
