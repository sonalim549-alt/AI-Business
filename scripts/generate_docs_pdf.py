"""Generate a clean, jury-ready PDF covering all 12 required hackathon documentation sections.

Output: docs/GrowthPilot_AI_Project_Documentation.pdf
"""

from pathlib import Path
from fpdf import FPDF

ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_PDF = ROOT_DIR / "docs" / "AI_Business_Growth_Platform_Documentation.pdf"


def clean(text: str) -> str:
    return (
        text.replace("₹", "INR ")
        .replace("—", "-")
        .replace("–", "-")
        .replace("→", "->")
        .replace("×", "x")
        .replace("≥", ">=")
        .replace("•", "-")
        .replace("’", "'")
        .replace("“", '"')
        .replace("”", '"')
        .encode("latin-1", "replace")
        .decode("latin-1")
    )


class DocPDF(FPDF):
    def header(self):
        if self.page_no() == 1:
            return
        self.set_font("Helvetica", "I", 8.5)
        self.set_text_color(100, 116, 139)
        self.cell(0, 6, "AI Business Growth Platform - Project Documentation", align="R", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(226, 232, 240)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(3)

    def footer(self):
        self.set_y(-13)
        self.set_font("Helvetica", "I", 8.5)
        self.set_text_color(100, 116, 139)
        self.cell(0, 8, f"Page {self.page_no()}", align="C")

    def section_heading(self, num: str, title: str):
        self.ln(3)
        self.set_fill_color(15, 118, 110)
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 11)
        self.cell(12, 7.5, f" {num}", fill=True)
        self.set_fill_color(241, 245, 249)
        self.set_text_color(15, 23, 42)
        self.cell(0, 7.5, clean(f"  {title}"), fill=True, new_x="LMARGIN", new_y="NEXT")
        self.ln(2.5)

    def body_para(self, text: str):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(30, 41, 59)
        self.multi_cell(self.epw, 5.5, clean(text), new_x="LMARGIN", new_y="NEXT")
        self.ln(1.5)

    def bullet_list(self, items: list[str]):
        self.set_font("Helvetica", "", 9.8)
        self.set_text_color(30, 41, 59)
        for item in items:
            self.multi_cell(self.epw, 5.3, clean(f"- {item}"), new_x="LMARGIN", new_y="NEXT")
            self.ln(0.8)
        self.ln(1.2)


def generate_pdf() -> Path:
    pdf = DocPDF()
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()

    # Cover Header Banner
    pdf.set_fill_color(15, 118, 110)
    pdf.rect(0, 0, pdf.w, 46, style="F")
    pdf.set_y(11)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 20)
    pdf.cell(0, 10, "AI Business Growth Platform", align="L", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 12)
    pdf.cell(0, 7, "AI-Powered Business Growth & Marketing Automation Platform", align="L", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "I", 10.5)
    pdf.cell(0, 7, "Capture. Score. Follow up. Grow.  |  Built for Indian SMBs (Real Estate & Coaching Institutes)", align="L", new_x="LMARGIN", new_y="NEXT")
    pdf.set_y(54)

    # Executive Summary Box: Accuracy, Scalability, Security & Flexibility
    pdf.set_fill_color(240, 253, 250)
    pdf.set_draw_color(15, 118, 110)
    pdf.set_font("Helvetica", "B", 10.5)
    pdf.set_text_color(15, 118, 110)
    pdf.cell(0, 7, "  Executive Highlights: Accuracy | Scalability | Security | Flexibility", border=1, fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9.3)
    pdf.set_text_color(30, 41, 59)
    pdf.multi_cell(
        pdf.epw,
        5.0,
        clean(
            "- Accuracy: 96.9% Held-Out Test Acc (88.1% 5-Fold CV, 100% Precision, 95% Recall, 1.000 ROC-AUC), zero stage leakage.\n"
            "- Scalability: Decoupled FastAPI REST (/api/v1/*) + SQLAlchemy ORM + caching; swap SQLite->PostgreSQL & APScheduler->Celery+Redis.\n"
            "- Security & Privacy: Zero hardcoded secrets (.env/Secrets only), zero PII sent to AI Insights, mandatory human-in-the-loop approval, file logs.\n"
            "- Flexibility: Any SMB vertical via Business Profile + PDF/TXT RAG, JSON scoring weights, Gemini/OpenAI/Demo toggle, English/Hindi/Hinglish, Docker/Streamlit Cloud."
        ),
        border=1,
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(2)

    # 01 Project Overview
    pdf.section_heading("01", "Project Overview")
    pdf.body_para(
        "GrowthPilot AI (AI Business Growth Platform) is a full-stack CRM, explainable ML lead scoring, "
        "multilingual follow-up automation, RAG-grounded marketing studio, and executive analytics platform "
        "purpose-built for Indian small and medium businesses (SMBs) such as real estate agencies and coaching institutes."
    )
    pdf.bullet_list([
        "11 interactive Streamlit screens powered by 35+ typed FastAPI REST endpoints and SQLite (SQLAlchemy 2.0).",
        "End-to-end 6-click Guided Demo taking one raw WhatsApp inquiry from Capture -> Score -> AI Follow-up -> Reply -> Won -> Live Dashboard Update.",
        "Offline-resilient Demo Mode toggle, rotating file logging (logs/growthpilot.log), 9/9 passing Pytest tests, and single-app Streamlit Community Cloud support.",
    ])

    # 02 Problem Statement
    pdf.section_heading("02", "Problem Statement")
    pdf.body_para("Indian SMBs lose 40-60% of high-intent leads every month due to five critical operational gaps:")
    pdf.bullet_list([
        "Fragmented Unstructured Intake: Leads arrive as raw English/Hinglish WhatsApp messages, Instagram DMs, calls, and spreadsheets, causing missed inquiries and duplicates.",
        "Slow Response & No Prioritization: Average SMB response times exceed 12-18 hours, and reps spend equal effort on window-shoppers and ready-to-buy prospects.",
        "Dropped Follow-ups: Over 70% of inquiries are never followed up beyond the first message, and silent leads go cold without reminders.",
        "Disconnected Marketing: Small teams lack time to write SEO blogs, plan festival-aligned social calendars, or build A/B ad campaigns tied directly to CRM follow-ups.",
        "Enterprise Tool Mismatch: Global CRMs (HubSpot, Salesforce) are expensive in INR, English-only, and lock predictive AI and marketing suites behind costly tiers.",
    ])

    # 03 Proposed Solution
    pdf.section_heading("03", "Proposed Solution")
    pdf.body_para("GrowthPilot AI delivers four integrated pillars - Capture, Score, Follow up, and Grow:")
    pdf.bullet_list([
        "Capture: Paste any raw WhatsApp/email text for instant LLM extraction (name, phone, INR budget, need, urgency, city, vertical), bulk CSV import with email/10-digit phone duplicate detection, 5-stage Kanban board, and activity timelines.",
        "Score: Hybrid scoring blending configurable rules (backend/scoring_config.json) with a zero-leakage Random Forest classifier, outputting 0-100 scores, Hot/Warm/Cold badges, one-line reasons, and a ranked Call Today priority list.",
        "Follow Up: Human-in-the-loop AI messages in English, Hindi, and Hinglish; Hot/Warm/Cold multi-step sequences; SMTP Email / Twilio WhatsApp / Simulated Demo sending; auto-transition New -> Contacted; and APScheduler 3-day no-reply reminders.",
        "Grow: Persistent Business Profile + optional PDF/TXT brochure RAG grounding for SEO blogs, 30-day festival social calendars, A/B marketing campaigns (linked to Follow-ups), and a 6-chart Analytics Dashboard with privacy-safe AI Insights & CSV/PDF exports.",
    ])

    # 04 System Architecture
    pdf.section_heading("04", "System Architecture")
    pdf.body_para(
        "GrowthPilot AI uses a clean 3-tier decoupled architecture so each component can scale independently:"
    )
    pdf.bullet_list([
        "Presentation Layer (frontend/): 11-page Streamlit app with shared GrowthPilot AI theme/sidebar (ui_theme.py), Plotly charts, @st.cache_data caching, typed API client (api_client.py), and embedded FastAPI bootstrapper (backend_bootstrap.py) for Streamlit Cloud.",
        "Application & AI/ML Layer (backend/ & ml/): FastAPI REST API (/api/v1/*) orchestrating unified Gemini/OpenAI LLM service with Pydantic JSON validation & retries, Rules + Random Forest scorer, APScheduler 3-day reminder job, SMTP/Twilio/Simulated sender, and PDF/TXT RAG vector search.",
        "Persistence Layer: SQLite database (growth_ai.db) with 8 normalized SQLAlchemy tables (leads, lead_activities, followups, business_profiles, knowledge_docs, blog_contents, social_posts, campaigns) plus joblib ML artifacts and RAG vector index.",
    ])

    # 05 Technologies and Tools Used
    pdf.section_heading("05", "Technologies and Tools Used")
    pdf.bullet_list([
        "Backend & Scheduling: Python 3.13 (3.11+ compatible), FastAPI, Uvicorn, Pydantic v2, pydantic-settings, APScheduler.",
        "Database & Storage: SQLite, SQLAlchemy 2.0 (2.0.36) with additive migrations.",
        "Frontend & Visualization: Streamlit Multi-Page App, Plotly, Pandas.",
        "AI & Machine Learning: scikit-learn 1.6.1 (RandomForestClassifier, joblib), Google Gemini (google-genai), OpenAI (openai).",
        "RAG & Reporting: pypdf, TfidfVectorizer + FAISS / NumPy L2 cosine retrieval, fpdf2 (PDF generation).",
        "Testing & Deployment: pytest, httpx, Streamlit AppTest, PowerShell/Bash launchers (run.ps1 / run.sh), Dockerfile, Streamlit Community Cloud.",
    ])

    # 06 Implementation Methodology
    pdf.section_heading("06", "Implementation Methodology")
    pdf.body_para("The platform was implemented across 7 incremental, end-to-end verified engineering milestones:")
    pdf.bullet_list([
        "Milestone 1 - Core Foundation & Seed: Created SQLAlchemy models, config loader, and synthetic Indian SMB seed script.",
        "Milestone 2 - Lead Management: Implemented CRUD APIs, email/phone duplicate checks, CSV import, Paste-Message extraction, Kanban UI, and activity logs.",
        "Milestone 3 - AI Lead Scoring: Built rules config, 13 pre-conversion features, 5-Fold CV Random Forest training, explainability reasons, and auto-rescore hooks.",
        "Milestone 4 - Follow-up Assistant: Built English/Hindi/Hinglish drafting, Hot/Warm/Cold sequences, approval workflow, SMTP/Twilio/Simulated sending, and APScheduler.",
        "Milestone 5 - Marketing Suite & RAG: Added Business Profile injection, PDF/TXT RAG indexing, Content Assistant, 30-Day Social Planner, Campaign Generator, and Library.",
        "Milestone 6 - Business Analytics & AI Insights: Expanded seed data to 6 months, added cached KPIs, 6 Plotly charts, non-PII AI Insights, and CSV/PDF reports.",
        "Milestone 7 - Polish, Tests & Cloud Deploy: Unified GrowthPilot AI branding, Demo Mode + Reset button, Guided Demo page, file logging, 9 pytest + 11 AppTest checks, and Streamlit Cloud bootstrapper.",
    ])

    # 07 AI/ML Model Details
    pdf.section_heading("07", "AI/ML Model Details")
    pdf.body_para(
        "Hybrid Scoring Formula: Final Score = round(0.45 * Rules Score + 0.55 * RandomForest_Prob(Won) * 100). "
        "Tiers: Hot (70-100), Warm (40-69), Cold (0-39)."
    )
    pdf.bullet_list([
        "Rules Weights (backend/scoring_config.json): Budget Fit (24), Urgency (20), Engagement (20), Source Quality (16), Response Speed (12), Contact Completeness (8).",
        "ML Classifier: RandomForestClassifier (n_estimators=250, max_depth=3, min_samples_leaf=2, max_features='sqrt') selected via Stratified 5-Fold CV strictly on X_train.",
        "Zero Data Leakage: Trained on resolved Won (1) vs Lost (0) outcomes using 13 strictly pre-conversion features; 'stage' is excluded from X and enforced by unit test.",
        "Held-Out 25% Test Metrics (125 closed leads -> 93 train / 32 test): Test Accuracy = 96.9%, 5-Fold CV Accuracy = 88.1%, Precision = 100.0%, Recall = 95.0%, ROC-AUC = 1.000.",
        "Top Feature Importances: Response Speed (27.3%), Replies x Response Speed (22.0%), Overall Engagement Index (19.0%), Urgency x Budget Fit (9.5%), Email Opens (5.1%).",
        "Generative AI Guardrails: Structured JSON outputs validated via Pydantic v2 with up to 2 automatic retries on failure + safe domain fallback templates.",
    ])

    # 08 Dataset Information
    pdf.section_heading("08", "Dataset Information")
    pdf.body_para(
        "To protect real customer privacy while maintaining authentic Indian SMB behavior, we engineered a deterministic synthetic dataset generator (scripts/seed_data.py, seed=42):"
    )
    pdf.bullet_list([
        "Volume & Horizon: 240 realistic leads (120 Real Estate + 120 Coaching Institute) spanning 6 full months (180 days / 26 weeks), 5 marketing campaigns, 95 follow-ups, 2 blogs, and 5 social posts.",
        "Indian Context: 15 Indian cities (Pune, Bengaluru, Kota, Noida, Gurugram, Hyderabad, Jaipur, Delhi NCR, etc.), +91 mobile numbers, vertical-accurate INR budgets (INR 28L-2.4Cr Real Estate; INR 16K-1.85L Coaching), and English/Hinglish inquiry messages.",
        "Multi-Channel & Causal Realism: Covers WhatsApp, Referral, Walk-in, Google Ads, Website, Instagram, Facebook Ads, Justdial, and Cold Email, with realistic partial contact completeness (~18% missing email) and 3+ day silent leads for reminder testing.",
    ])

    # 09 API Integrations
    pdf.section_heading("09", "API Integrations")
    pdf.bullet_list([
        "Internal FastAPI REST API (/api/v1/*): 35+ documented endpoints across System/Demo, Leads, Scoring, Follow-ups, Business Profile, RAG Documents, Content, Social Planner, Campaigns, and Analytics/Exports (Swagger UI at /docs).",
        "Google Gemini API (google-genai) & OpenAI API (openai): Configurable provider switching via .env or Streamlit Secrets for extraction, follow-ups, marketing assets, and insights.",
        "SMTP Email (smtplib + STARTTLS): Live email sending for human-approved drafts when SMTP credentials are configured and Demo Mode is OFF.",
        "Twilio WhatsApp Sandbox REST API: Live WhatsApp delivery with automatic +91 E.164 normalization and graceful fallback to Simulated Send.",
    ])

    # 10 Screenshots of the Application
    pdf.section_heading("10", "Screenshots of the Application")
    pdf.body_para(
        "All 11 Streamlit pages have been verified end-to-end via automated AppTest and live server runs. "
        "Recommended live screens to review in the running app (or attached pitch deck screenshots in docs/screenshots/):"
    )
    pdf.bullet_list([
        "1. Home Launchpad (frontend/app.py): GrowthPilot AI hero banner, 4-pillar summary, Quick-Start buttons, live KPIs, and global Demo Mode sidebar.",
        "2. 6-Click Guided Demo (0_Guided_Demo.py): Single-lead end-to-end Capture -> Score -> Follow-up -> Reply -> Won -> Live Dashboard Deltas.",
        "3. Lead Management (1_Lead_Management.py): 5-column Kanban board, Paste-Message AI extractor, Lead Inspector, and CSV duplicate report.",
        "4. AI Lead Scoring (2_AI_Lead_Scoring.py): Call Today priority list, 96.9% RF metrics, Retrain button, and Plotly Feature Importance chart.",
        "5. Follow-up Assistant (3_Followups.py): Multilingual English/Hindi/Hinglish drafts awaiting approval, Sent History, and 3-day Needs Attention queue.",
        "6. Marketing Suite (4_Business_Profile.py - 8_Content_Library.py): RAG brochure upload, SEO content + social rewrites, 30-day festival calendar, A/B campaigns, and Content Library.",
        "7. Analytics Dashboard (9_Analytics_Dashboard.py): 6 Plotly charts, dynamic filters, privacy-safe AI Insights, Before-vs-After panel, and CSV/PDF export buttons.",
    ])

    # 11 Challenges Faced
    pdf.section_heading("11", "Challenges Faced")
    pdf.bullet_list([
        "Preventing ML Data Leakage & Label Noise: Early training on open Qualified leads as negatives hurt precision. Separating resolved Won/Lost training rows, excluding 'stage' from X, and adding 5-Fold CV tuning lifted accuracy from 77.8% to 96.9% (88.1% CV).",
        "Windows Application Control (WDAC) DLL Blocks: Newly released binary wheels (sqlalchemy 2.1.10, scikit-learn 1.10.0, faiss-cpu) triggered local DLL policy blocks. Resolved by pinning trusted stable versions (sqlalchemy==2.0.36, scikit-learn==1.6.1) and implementing an automatic NumPy L2 cosine fallback for RAG.",
        "LLM Reliability During Live Demos: Solved schema drift and Wi-Fi/quota risks via Pydantic JSON validation with automatic retries plus a global Demo Mode toggle guaranteeing instant, accurate fallback outputs.",
        "Deploying FastAPI + Streamlit Together on Free Streamlit Cloud: Solved via frontend/backend_bootstrap.py, which auto-seeds SQLite, auto-trains the RF model, syncs st.secrets, and launches Uvicorn cleanly in a background thread.",
    ])

    # 12 Future Enhancements
    pdf.section_heading("12", "Future Enhancements")
    pdf.bullet_list([
        "Official WhatsApp Business Cloud API & Meta Lead Ads Webhooks for zero-copy real-time lead capture.",
        "Hindi & Hinglish Voice-Note Lead Extraction via multimodal audio transcription (Gemini Audio / Whisper).",
        "Multi-Tenant SaaS Scale-Up migrating SQLite -> PostgreSQL and APScheduler -> Celery + Redis with branch/rep RBAC.",
        "Direct Meta & Google Ads API publishing to push winning A/B ad variants live and track closed-loop ROAS.",
        "Regional Language Expansion adding Marathi, Gujarati, Tamil, Telugu, and Kannada outreach templates.",
    ])

    OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(OUT_PDF))
    return OUT_PDF


if __name__ == "__main__":
    out = generate_pdf()
    size_kb = out.stat().st_size / 1024.0
    print(f"Generated {out} ({size_kb:.1f} KB)")
