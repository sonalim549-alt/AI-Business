import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd
import streamlit as st

from frontend.api_client import APIError, api
from frontend.ui_theme import APP_NAME, LOGO_SVG, TAGLINE, render_brand_sidebar, safe_page_link

st.set_page_config(
    page_title=f"{APP_NAME} | {TAGLINE}",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

health = render_brand_sidebar()
if health is None:
    st.stop()

# Hero Banner
st.markdown(
    f"""
    <div class="gp-hero">
        <div style="display:flex; align-items:center; gap:14px;">
            {LOGO_SVG}
            <div>
                <div class="gp-tagline">{TAGLINE}</div>
                <h1>{APP_NAME}</h1>
            </div>
        </div>
        <p style="margin-top:0.55rem;">
            An all-in-one AI-Powered Business Growth &amp; Marketing Automation copilot built for Indian small businesses
            (Real Estate &amp; Coaching Institutes) — turning raw WhatsApp/email inquiries into closed revenue.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# 4-Step Product Pillar Overview
p1, p2, p3, p4 = st.columns(4)
with p1:
    with st.container(border=True):
        st.markdown("### 1. Capture")
        st.caption("Paste raw WhatsApp/email inquiries for instant LLM extraction, bulk CSV import with duplicate detection & Kanban pipeline.")
with p2:
    with st.container(border=True):
        st.markdown("### 2. Score")
        st.caption("Hybrid Rules (0–100) + zero-leakage Random Forest model tags every lead Hot/Warm/Cold with a plain-English reason.")
with p3:
    with st.container(border=True):
        st.markdown("### 3. Follow Up")
        st.caption("Human-in-the-loop AI messages in English, Hindi & Hinglish, Hot/Warm/Cold sequences & 3-day no-reply alerts.")
with p4:
    with st.container(border=True):
        st.markdown("### 4. Grow")
        st.caption("RAG-grounded blogs, 30-day festival social calendars, A/B ad campaigns & live Analytics with AI Insights + PDF export.")

# Quick-Start Navigation Strip
st.subheader("⚡ Quick-Start Launchpad")
q1, q2, q3, q4, q5 = st.columns(5)
with q1:
    safe_page_link("pages/0_Guided_Demo.py", "60-Sec Guided Demo", icon="🎬")
with q2:
    safe_page_link("pages/1_Lead_Management.py", "Lead Management", icon="📋")
with q3:
    safe_page_link("pages/2_AI_Lead_Scoring.py", "AI Lead Scoring", icon="🎯")
with q4:
    safe_page_link("pages/3_Followups.py", "Follow-up Queue", icon="💬")
with q5:
    safe_page_link("pages/9_Analytics_Dashboard.py", "Analytics & Insights", icon="📊")

st.divider()

# Live Platform Snapshot
try:
    summary = api.summary()
except APIError as exc:
    st.error(f"Failed to load workspace summary: {exc}")
    st.stop()

counts = summary["counts"]
tiers = summary["by_tier"]

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Leads", counts["leads"])
k2.metric("🔥 Hot Leads", tiers.get("Hot", 0))
k3.metric("💬 Follow-ups", counts["followups"])
k4.metric("📣 Campaigns", counts["campaigns"])
k5.metric("✍️ Content & Social", counts["blogs"] + counts["social_posts"])

col_left, col_right = st.columns([1.2, 1.0])

with col_left:
    st.subheader("Pipeline Snapshot by Stage")
    stage_order = ["New", "Contacted", "Qualified", "Won", "Lost"]
    stage_data = {s: summary["by_stage"].get(s, 0) for s in stage_order}
    st.bar_chart(pd.Series(stage_data, name="Leads"), color="#0F766E")

with col_right:
    st.subheader("Lead Mix by Vertical & Tier")
    v_df = pd.DataFrame(list(summary["by_vertical"].items()), columns=["Vertical", "Leads"])
    st.dataframe(v_df, width="stretch", hide_index=True)

    t_df = pd.DataFrame(
        [{"Score Tier": t, "Leads": tiers.get(t, 0)} for t in ("Hot", "Warm", "Cold")]
    )
    st.dataframe(t_df, width="stretch", hide_index=True)

with st.expander("📋 Preview Latest Leads in Workspace"):
    recent_df = pd.DataFrame(summary["recent_leads"])
    if not recent_df.empty:
        recent_df["Budget (INR)"] = recent_df["budget"].apply(lambda x: f"₹{x:,.0f}")
        st.dataframe(
            recent_df[
                ["id", "name", "business_vertical", "city", "source", "stage", "score_tier", "final_score", "Budget (INR)"]
            ],
            width="stretch",
            hide_index=True,
        )
    else:
        st.info("No leads found yet. Click **🔄 Reset Demo Data** in the sidebar to populate 240 realistic Indian SMB leads.")
