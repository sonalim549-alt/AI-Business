# 🎬 GrowthPilot AI — 3-Minute Hackathon Demo Script & Judge Q&A

**Project:** GrowthPilot AI  
**Tagline:** *Capture. Score. Follow up. Grow.*  
**Recommended Setup Before Stepping On Stage:**
1. Run `.\run.ps1` and verify `http://localhost:8501` is open in full screen.
2. Confirm **🧪 Demo Mode** is toggled **ON** in the sidebar (guarantees zero API latency or Wi-Fi failures!).
3. Click **🔄 Reset Demo Data** once right before your pitch so you start with clean 6-month data (240 leads).

---

## ⏱️ 3-Minute Live Demo Flow

### 0:00 – 0:25 | The Hook & Home Screen (`app.py`)
- **Click:** Start on the **Home** page.
- **Say:**
  > *"Hi judges! Indian small businesses — like real estate brokers and coaching institutes — lose over half their leads because inquiries pile up on WhatsApp, replies go out 18 hours late, and marketing gets ignored. Meet **GrowthPilot AI**: Capture. Score. Follow up. Grow. One lightweight AI copilot that turns raw WhatsApp chats into closed revenue."*
- **Point out:** The 4-step pillar strip (`Capture → Score → Follow Up → Grow`) and live KPIs (`240 leads`, `5 campaigns`, `95 follow-ups`).

### 0:25 – 1:25 | The Star Moment: 60-Second Guided Demo (`0_Guided_Demo.py`)
- **Click:** Click **🎬 60-Sec Guided Demo** from the Quick-Start Launchpad.
- **Step 1 (Capture):** Click **1️⃣ Extract & Auto-Create Lead**.
  > *"Here's a raw WhatsApp message in Pune asking for a ₹1.15 Cr 3BHK flat. In one click, AI extracts the name, phone, INR budget, need, and High urgency — and checks duplicates automatically."*
- **Step 2 (Score):** Click **2️⃣ Compute Rules + ML Score & Explainability**.
  > *"Instantly, our hybrid engine combines configurable business rules with a zero-leakage Random Forest model trained on closed outcomes. It gives a 0–100 score, a Hot/Warm/Cold badge, and a one-line reason — no black boxes."*
- **Step 3 (AI Follow-up):** Select `WhatsApp` + `Hinglish`, click **3️⃣A Draft AI Follow-up**, then **3️⃣B ✅ Approve & Send**.
  > *"Next, GrowthPilot drafts a warm Hinglish WhatsApp reply using the lead's budget and notes. Crucially, we enforce human-in-the-loop approval — nothing ever sends unapproved. Approving logs it to the timeline and auto-moves the stage from New to Contacted."*
- **Step 4 & 5 (Reply → Won):** Click **4️⃣ 💬 Simulate Lead Reply**, then **5️⃣ 🏆 Mark Lead as Won**.
  > *"When the customer replies, the score updates live and clears our 3-day no-reply reminder. Marking the deal Won immediately flows into our live revenue dashboard."*
- **Step 6 (Dashboard Impact):** Point to the live deltas (`Total Leads +1`, `Won Deals +1`, `Won Revenue +₹1.15 Cr`).

### 1:25 – 2:05 | ML Trust, Follow-up Queue & Marketing Suite (Quick Tour)
- **Click:** Open **AI Lead Scoring** (`2_AI_Lead_Scoring.py`) → show **📞 Call Today** list & **🤖 Feature Importance chart** (mention `96.9%` test accuracy, `88.1%` 5-fold CV, zero stage leakage).
- **Click:** Open **Followups** (`3_Followups.py`) → briefly show the **🚨 Needs attention** tab (APScheduler 3-day no-reply alerts).
- **Click:** Open **Campaign Generator** (`7_Campaign_Generator.py`) → scroll past the channel budget pie chart, Variant A/B ad copy, and point to **💬 Create follow-up for this campaign's leads**.
  > *"Everything is connected — our Business Profile and optional PDF brochure RAG ground every blog, 30-day festival social calendar, and A/B ad campaign, and any campaign can directly draft follow-ups for matching leads."*

### 2:05 – 2:50 | Analytics Dashboard, AI Insights & Exports (`9_Analytics_Dashboard.py`)
- **Click:** Open **Analytics Dashboard** (`9_Analytics_Dashboard.py`).
- **Click:** Filter by `Source = WhatsApp` or `Last 90 Days` so judges see all 6 Plotly charts + period-over-period KPIs update instantaneously.
- **Scroll to AI Insights:**
  > *"Instead of raw spreadsheets, GrowthPilot sends ONLY aggregated non-PII metrics to the LLM to surface 5 plain-English actions — like which channel converts best and where the funnel leaks."*
- **Scroll to Before vs After & Exports:** Point to the clearly-labelled Demo Benchmark panel and click **⬇️ Download Executive Summary (PDF)**.

### 2:50 – 3:00 | Strong Close
- **Say:**
  > *"Built end-to-end with FastAPI, SQLite, scikit-learn, APScheduler, RAG, and Streamlit — with full pytest coverage and offline-resilient Demo Mode. GrowthPilot AI helps Indian SMBs stop leaking leads and grow predictably. Thank you — happy to take questions!"*

---

## 🎤 Top 5 Likely Judge Questions & Crisp Answers

### Q1. How do you handle customer data privacy (PII) when calling external LLMs?
> *"Great question. Two safeguards are built in: First, in our Analytics AI Insights module, we **never send personal data** (no lead names, emails, or phone numbers) — only aggregated counts, rates, and INR totals. Second, for per-lead drafting, we keep all data in local SQLite, enforce human-in-the-loop approval before any message leaves the app, and our unified `llm_service.py` can easily point to a private/local LLM endpoint (like Ollama or VPC-hosted Gemini/Vertex AI) via `.env` without changing a single router."*

### Q2. What if the AI Lead Score is wrong or biased on a small business's early data?
> *"We designed specifically for small-data cold start and transparency: (1) We use a **hybrid blend** — configurable business rules (`scoring_config.json`) carry 45% weight so scores are sensible even on Day 1 before enough Won/Lost history exists. (2) We prevent **data leakage** by strictly excluding `stage` from `X` and tuning via 5-fold cross-validation. (3) Every score shows a **one-line human reason** plus a full rules-vs-ML breakdown, and sales reps can override or retrain anytime with one click as real outcomes accumulate."*

### Q3. What is your business model and pricing for Indian SMBs?
> *"Simple SaaS priced for India, not Silicon Valley:*
> - ***Starter (₹999/month):** Up to 500 leads, AI scoring, WhatsApp/Email drafts, 1 user.*
> - ***Growth (₹2,499/month):** Up to 5,000 leads, 30-day social planner, RAG brochure grounding, campaign generator, 5 users.*
> - ***Agency / Multi-Branch (₹6,999/month):** Multi-branch analytics, custom CRM webhooks, unlimited RAG docs.*
> *Even a single extra closed coaching admission (₹1L) or real estate brokerage deal (₹1.5L+) pays for 3+ years of GrowthPilot AI."*

### Q4. How are you different from HubSpot, Zoho CRM, or LeadSquared?
> *"Three key differentiators for Indian SMBs: (1) **Zero-friction WhatsApp-first capture** — paste raw Hinglish messages instead of forcing manual form entry. (2) **Built-in multilingual AI + marketing execution** — HubSpot charges extra add-ons for content, campaigns, and predictive scoring, whereas GrowthPilot unifies CRM, explainable ML scoring, Hinglish/Hindi follow-ups, festival social calendars, and PDF analytics in one affordable tool. (3) **Human-in-the-loop safety** — SMB owners trust AI drafts when they can edit and approve every WhatsApp message before it goes out."*

### Q5. Will this architecture scale beyond SQLite and Streamlit?
> *"Yes — our clean separation between the **FastAPI REST backend** (`backend/`) and the **Streamlit client** (`frontend/api_client.py`) makes scaling straightforward:*
> 1. *Database: Swap `DATABASE_URL` in `.env` from SQLite to **PostgreSQL** via SQLAlchemy with zero ORM code rewrite.*
> 2. *Background Jobs: Replace in-process APScheduler with **Celery + Redis** for multi-tenant reminder queues and webhook bursts.*
> 3. *Frontend: Since every capability is exposed as clean versioned REST endpoints (`/api/v1/*`), we can swap or add a **Next.js / React mobile PWA** on top of the exact same FastAPI backend."*
