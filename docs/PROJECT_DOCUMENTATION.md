# AI Business Growth Platform - Project Documentation

**Submitted By:** Sonali Moghe  
**College / University:** GLA University  
**Tagline:** Capture. Score. Follow up. Grow.  
**Target Domain:** Indian Small & Medium Businesses (Real Estate & Coaching Institutes)  
**Tech Stack:** Python, FastAPI, SQLAlchemy (SQLite), Streamlit, scikit-learn, Gemini/OpenAI API, APScheduler, RAG  
**GitHub Repository:** https://github.com/sonalim549-alt/AI-Business  
**Live Demo:** https://ai-business-iazvhfkb2tij7c6c93dcka.streamlit.app/

---

## 01. Project Overview

AI Business Growth Platform is a full-stack web application built to help Indian small and medium businesses (SMBs) capture incoming customer inquiries, prioritize serious buyers using explainable machine learning, send human-approved multilingual follow-ups, generate brand-consistent marketing assets, and track sales performance from a single workspace.

The application includes 11 Streamlit pages connected to 35+ typed FastAPI REST endpoints, a 6-month synthetic Indian SMB dataset (240 leads, 5 campaigns, 95 follow-ups), a 6-click Guided Demo, a sidebar Demo Mode toggle for offline reliability, and 12 automated Pytest unit and security tests.

---

## 02. Problem Statement

Small businesses across India, especially real estate agencies and coaching institutes (JEE, NEET, UPSC, IELTS), operate with lean 2 to 10 member teams and face five recurring growth bottlenecks:

1. **Unstructured Inquiry Chaos:** Customer leads arrive across personal WhatsApp chats, Instagram DMs, phone calls, walk-ins, and web forms in mixed English and Hinglish. Manual entry into spreadsheets causes missed details and duplicate contacts.
2. **Slow Response Time and Blind Calling:** Average SMB response time exceeds 12 to 18 hours, and sales reps call window-shoppers and ready buyers in random order.
3. **High Follow-up Drop-off:** Over 70% of prospects are never contacted again after the first call or brochure send, and leads who stay silent for 3+ days are forgotten.
4. **Disconnected Marketing:** Writing SEO blogs, planning Indian festival social media calendars, and preparing A/B ad copy takes hours every week and stays separate from the sales pipeline.
5. **High Cost of Foreign CRMs:** Enterprise platforms (HubSpot, Salesforce, Zoho Enterprise) are expensive for small Indian teams and focus primarily on English-only workflows.

---

## 03. Proposed Solution

AI Business Growth Platform unifies sales CRM, machine learning lead scoring, and marketing automation into four connected stages (Capture, Score, Follow Up, Grow):

- **Intelligent Lead Management:** Searchable CRM table and 5-stage Kanban board (`New`, `Contacted`, `Qualified`, `Won`, `Lost`), raw WhatsApp/email text parsing via LLM, CSV bulk import with automatic email and 10-digit phone duplicate detection, and per-lead activity logs.
- **Hybrid AI Lead Scoring:** Combines configurable rules (`backend/scoring_config.json`, 45% weight) with a zero-leakage scikit-learn Random Forest model (55% weight) to calculate a 0-100 score, tag Hot (70+), Warm (40-69), or Cold (<40), provide a plain-English reason, and rank open leads in a Call Today list.
- **Human-in-the-Loop Follow-up Assistant:** Drafts personalized WhatsApp or email messages in English, Hindi, or Hinglish (`friendly`, `professional`, `urgent`), auto-builds score-based sequences (Hot: 1h/D1/D3, Warm: D1/D4/D7, Cold: D3/D10), requires human approval before sending (SMTP, Twilio WhatsApp, or Simulated Mode), moves leads from `New` to `Contacted` on first send, and runs APScheduler every 15 minutes to flag leads silent for 3+ days.
- **Content Marketing, 30-Day Social Planner & Campaign Generator:** Uses a saved Business Profile plus optional PDF/TXT RAG document uploads to generate SEO content (with LinkedIn, Instagram, and WhatsApp rewrites), 30-day festival-aware social calendars with CSV export, and structured A/B ad campaigns linked directly to the follow-up queue.
- **Business Analytics & Privacy-Safe AI Insights:** Cached 6-chart Plotly dashboard with period-over-period KPIs, filters, aggregated AI insights (no personal customer data sent to external LLMs), a demo Before-vs-After panel, and 1-click CSV and PDF executive exports.

---

## 04. System Architecture

The system follows a decoupled three-tier architecture:

1. **Presentation Layer (`frontend/`):** 11 Streamlit pages (`app.py` plus `pages/0_Guided_Demo.py` through `9_Analytics_Dashboard.py`), shared UI theme (`ui_theme.py`), HTTP API client (`api_client.py`), and an automatic embedded FastAPI launcher (`backend_bootstrap.py`) for single-app Streamlit Community Cloud hosting.
2. **Application & AI/ML Layer (`backend/` & `ml/`):** FastAPI routers (`leads.py`, `scoring.py`, `followups.py`, `content.py`, `campaigns.py`, `analytics.py`), service layer (`llm_service.py`, `scoring_service.py`, `followup_service.py`, `rag_service.py`, `marketing_service.py`, `analytics_service.py`), security headers, rate limiting, and rotating file logs (`logs/growthpilot.log`).
3. **Persistence Layer (`growth_ai.db` & `ml/artifacts/`):** 8 SQLAlchemy tables (`leads`, `lead_activities`, `followups`, `business_profiles`, `knowledge_docs`, `blog_contents`, `social_posts`, `campaigns`), trained Random Forest artifact (`lead_rf_model.joblib`), metrics (`model_metrics.json`), and local RAG vector index.

---

## 05. Technologies and Tools Used

- **Language:** Python 3.13 (compatible with Python 3.11+)
- **Backend API:** FastAPI, Uvicorn, Pydantic v2, `pydantic-settings`, `python-dotenv`, `python-multipart`
- **Database & ORM:** SQLite, SQLAlchemy 2.0
- **Frontend & Charts:** Streamlit, Plotly, Pandas
- **Machine Learning:** `scikit-learn`, NumPy, `joblib`
- **Generative AI & RAG:** Google Gemini (`google-genai`), OpenAI (`openai`), `pypdf`, `TfidfVectorizer` + L2 cosine similarity
- **Automation & Messaging:** APScheduler, Python `smtplib` (SMTP), Twilio WhatsApp Sandbox REST API
- **Exports & Testing:** `fpdf2`, `pytest`, `httpx`, Streamlit `AppTest`
- **Deployment:** PowerShell (`run.ps1`), Bash (`run.sh`), `Dockerfile`, Streamlit Community Cloud

---

## 06. Implementation Methodology

The project was developed and tested across 7 structured phases:

1. **Phase 1 (Schema & Seed Data):** Built SQLAlchemy models, config settings, and the 240-lead Indian SMB seed script.
2. **Phase 2 (Lead Management):** Implemented CRUD APIs, CSV import with duplicate checks, raw message LLM extraction, Kanban view, and activity logs.
3. **Phase 3 (AI Lead Scoring):** Created configurable scoring weights, leakage-free feature engineering, 5-Fold CV Random Forest training, explanations, and Call Today ranking.
4. **Phase 4 (Follow-up Automation):** Built multilingual message drafting, Hot/Warm/Cold sequences, human approval queue, SMTP/Twilio/Simulated sending, and APScheduler 3-day reminders.
5. **Phase 5 (Marketing Suite & RAG):** Added Business Profile context, PDF/TXT RAG retrieval, SEO Content Assistant, 30-Day Social Planner, Campaign Generator, and Content Library.
6. **Phase 6 (Analytics & Exports):** Built cached aggregations, 6 Plotly charts, zero-PII AI insights, and CSV/PDF reports.
7. **Phase 7 (Polish, Security & Deployment):** Added 6-Click Guided Demo, Demo Mode toggle, security middleware (headers, rate limiting, upload size caps), 12 pytest tests, and Streamlit Cloud deployment.

---

## 07. AI/ML Model Details

- **Hybrid Formula:** `final_score = round(0.45 * rules_score + 0.55 * ml_probability * 100)`
- **Rules Rubric (`backend/scoring_config.json`):** Budget Fit (24), Urgency (20), Engagement (20), Source Quality (16), Response Speed (12), Contact Completeness (8).
- **Random Forest Classifier:** Trained on resolved outcomes (`Won = 1` vs `Lost = 0`; 125 closed leads split 93 train / 32 test) using 13 strictly pre-conversion features including interaction terms (`urgency x budget_fit`, `replies x response_speed`). The `stage` column is never passed to the model (verified in `tests/test_lead_scoring.py`).
- **Validation Metrics:** Test Accuracy `96.9%`, 5-Fold CV Accuracy `88.1%`, Precision `100.0%`, Recall `95.0%`, ROC-AUC `1.000`.
- **LLM Reliability:** Every structured JSON call validates output with Pydantic v2, retries on schema failure, and falls back to domain-specific templates in Demo Mode or offline environments.

---

## 08. Dataset Information

- **Size & Domain:** 240 synthetic Indian SMB leads (120 Real Estate + 120 Coaching Institute) spanning 6 months (180 days), generated deterministically (`seed=42`) via `scripts/seed_data.py`.
- **Realism:** Covers 15 Indian cities, `+91` phone numbers, realistic INR budgets (`INR 28L - 2.4Cr` Real Estate; `INR 16K - 1.85L` Coaching), English/Hinglish inquiries, 5 marketing campaigns, 95 follow-ups, 2 starter blogs, and 5 social posts.

---

## 09. API Integrations

- **Internal REST API:** 35+ endpoints under `/api/v1/` (interactive documentation at `/docs`) for leads, scoring, follow-ups, business profile, RAG documents, content, social posts, campaigns, and analytics.
- **External Integrations:** Google Gemini / OpenAI API for text and JSON generation, TLS SMTP (`smtplib`) for live email delivery, and Twilio WhatsApp Sandbox REST API for WhatsApp delivery (with Simulated Send fallback).

---

## 10. Screenshots of the Application

All 8 live application screenshots are saved under `docs/screenshots/`:

1. `01_home.png` - Home Launchpad & Platform Overview
2. `02_guided_demo.png` - 6-Click Guided Demo Flow
3. `03_lead_management.png` - Intelligent Lead Management (CRM Table, Kanban & AI Extract)
4. `04_ai_lead_scoring.png` - AI Lead Scoring & Call-Today Priority Queue
5. `05_followups.png` - Automated Multilingual Follow-up Assistant
6. `06_analytics_dashboard.png` - Business Analytics Dashboard & AI Insights
7. `07_social_planner.png` - 30-Day Social Media Content Planner
8. `08_campaign_generator.png` - AI Marketing Campaign Generator

---

## 11. Challenges Faced

1. **Preventing Data Leakage in Lead Scoring:** Treating open `Qualified` leads as negative labels initially dropped precision to `77.8%`. Restricting training strictly to resolved `Won`/`Lost` outcomes, removing `stage` from features, adding pre-conversion interaction features, and applying 5-Fold CV tuning lifted held-out test accuracy to `96.9%` (`100.0%` precision).
2. **Windows DLL Compatibility:** Certain newly released C/Cython wheels (`sqlalchemy 2.1.10`, `scikit-learn 1.10.0`, `faiss-cpu`) were blocked by Windows Application Control policies locally while older pins compiled slowly on Linux cloud servers. Using PEP 508 platform markers in `requirements.txt` and an automatic NumPy L2 cosine fallback in `rag_service.py` resolved both local Windows and Linux cloud builds.
3. **LLM Output Consistency & Offline Resilience:** Wrapped all LLM calls in Pydantic JSON validation with automatic retries and built a global Demo Mode toggle so the platform stays stable even without an active internet connection or API quota.
4. **Running FastAPI + Streamlit Together on Streamlit Community Cloud:** Created `frontend/backend_bootstrap.py` using `@st.cache_resource` to auto-seed SQLite, auto-train the Random Forest model, load `st.secrets`, and launch FastAPI in a background thread.

---

## 12. Future Enhancements

- Native WhatsApp Business Cloud API and Meta Lead Ads webhooks for automatic real-time lead ingestion.
- Hindi and Hinglish WhatsApp voice-note transcription directly into structured CRM leads.
- Multi-tenant scaling with PostgreSQL, Celery + Redis background workers, and role-based access control.
- Direct Meta Marketing API and Google Ads API publishing with live ROAS sync.
- Regional Indian language expansion (Marathi, Gujarati, Tamil, Telugu, Bengali, and Kannada).
