import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st

from frontend.api_client import APIError, api
from frontend.ui_theme import render_brand_sidebar, safe_page_link

st.set_page_config(
    page_title="Guided Demo | AI Business Growth Platform",
    page_icon="🎬",
    layout="wide",
)

health = render_brand_sidebar()
if health is None:
    st.stop()

DEMO_SCENARIOS = {
    "Real Estate (Pune 3BHK — ₹1.15 Cr)": (
        "Namaste! My name is Siddharth Deshmukh. Saw your Baner, Pune 3BHK project on Instagram. "
        "Looking for a ready-to-move 3BHK flat around 1.15 Cr, SBI home loan pre-approved. "
        "Please call urgently on +91 98230-77411 to book a site visit this weekend."
    ),
    "Coaching Institute (Kota NEET — ₹1.45 L)": (
        "Namaste, I am Kavita Agarwal from Kota (kavita.agarwal.demo@gmail.com, +91 97821-66544). "
        "Looking to enroll my daughter immediately in the 2-year NEET UG Classroom Foundation batch. "
        "Fee budget is around 1.45 lakh. Can we book a demo class tomorrow?"
    ),
}


def format_inr(amount: float) -> str:
    if amount >= 1_00_00_000:
        return f"₹{amount / 1_00_00_000:.2f} Cr"
    if amount >= 1_00_000:
        return f"₹{amount / 1_00_000:.2f} L"
    return f"₹{amount:,.0f}"


def _init_demo_state() -> None:
    if "gd_step" not in st.session_state:
        st.session_state["gd_step"] = 1
    if "gd_baseline" not in st.session_state:
        try:
            ov = api.get_analytics_overview(refresh=True)
            st.session_state["gd_baseline"] = ov["kpis"]
        except APIError:
            st.session_state["gd_baseline"] = None


_init_demo_state()

h_left, h_right = st.columns([3.2, 1.0])
with h_left:
    st.title("🎬 Guided Demo — One Lead, End-to-End in 6 Clicks")
    st.caption("Watch AI Business Growth Platform take one raw WhatsApp inquiry through Capture → Score → AI Follow-up → Reply → Won → Live Dashboard Update.")
with h_right:
    if st.button("🔁 Restart Guided Demo", width="stretch"):
        lead_id = st.session_state.get("gd_lead_id")
        if lead_id:
            try:
                api.delete_lead(lead_id)
            except APIError:
                pass
        for k in ["gd_step", "gd_lead_id", "gd_draft_id", "gd_score_data", "gd_baseline", "gd_reply_res"]:
            st.session_state.pop(k, None)
        st.rerun()

# Visual 6-Step Progress Bar
step_now = st.session_state["gd_step"]
step_names = [
    "1. Capture",
    "2. AI Score",
    "3. AI Follow-up",
    "4. Lead Reply",
    "5. Deal Won",
    "6. Dashboard",
]
p_cols = st.columns(6)
for i, label in enumerate(step_names, start=1):
    if i < step_now:
        p_cols[i - 1].success(f"✅ {label}")
    elif i == step_now:
        p_cols[i - 1].info(f"▶️ {label}")
    else:
        p_cols[i - 1].caption(f"○ {label}")

st.progress(min(1.0, (step_now - 1) / 5.0))
st.divider()

# --- STEP 1: CAPTURE ---
with st.container(border=True):
    st.subheader("Step 1 — Capture Raw WhatsApp Inquiry (LLM Extraction)")
    scen_name = st.selectbox("Choose Indian SMB Demo Scenario", list(DEMO_SCENARIOS.keys()))
    raw_msg = st.text_area("Incoming WhatsApp Message", value=DEMO_SCENARIOS[scen_name], height=95)

    if st.button("1️⃣ Extract & Auto-Create Lead", type="primary", disabled=step_now > 1):
        with st.spinner("Extracting name, phone, INR budget, need & urgency..."):
            try:
                res = api.extract_and_create_lead(
                    raw_message=raw_msg.strip(),
                    source="WhatsApp",
                    auto_create=True,
                    allow_duplicate=True,
                )
                lead = res["lead"]
                st.session_state["gd_lead_id"] = lead["id"]
                st.session_state["gd_step"] = 2
                st.success(f"Captured Lead #{lead['id']}: **{lead['name']}** ({format_inr(lead['budget'])}, Urgency: {lead['urgency']})")
                st.rerun()
            except APIError as exc:
                st.error(str(exc))

    if st.session_state.get("gd_lead_id"):
        try:
            cur_lead = api.get_lead(st.session_state["gd_lead_id"])
            c1, c2, c3, c4, c5 = st.columns(5)
            c1.metric("Lead", f"#{cur_lead['id']} {cur_lead['name']}")
            c2.metric("Phone", cur_lead.get("phone") or "—")
            c3.metric("Budget", format_inr(cur_lead["budget"]))
            c4.metric("Urgency", cur_lead["urgency"])
            c5.metric("Current Stage", cur_lead["stage"])
        except APIError:
            cur_lead = None
    else:
        cur_lead = None

# --- STEP 2: SCORE ---
if step_now >= 2 and cur_lead:
    with st.container(border=True):
        st.subheader("Step 2 — Hybrid AI Lead Scoring (Rules + Random Forest)")
        if st.button("2️⃣ Compute Rules + ML Score & Explainability", type="primary", disabled=step_now > 2):
            with st.spinner("Running configurable rules + Random Forest classifier..."):
                try:
                    sc = api.score_lead(cur_lead["id"])
                    st.session_state["gd_score_data"] = sc
                    st.session_state["gd_step"] = 3
                    st.rerun()
                except APIError as exc:
                    st.error(str(exc))

        sc = st.session_state.get("gd_score_data")
        if sc:
            s1, s2, s3 = st.columns(3)
            s1.metric("Rules Score", f"{sc['rules_score']}/100")
            s2.metric("Random Forest Score", f"{sc['ml_score']}/100")
            badge_icon = {"Hot": "🔥", "Warm": "🌤️", "Cold": "❄️"}.get(sc["score_tier"], "•")
            s3.metric("Blended Final Score", f"{badge_icon} {sc['final_score']} ({sc['score_tier']})")
            st.info(f"**Why this score:** {sc['score_reason']}")

# --- STEP 3: AI FOLLOW-UP ---
if step_now >= 3 and cur_lead:
    with st.container(border=True):
        st.subheader("Step 3 — Personalized AI Follow-up (Human-in-the-Loop Approval)")
        fc1, fc2, fc3 = st.columns(3)
        fu_ch = fc1.selectbox("Channel", ["WhatsApp", "Email"], key="gd_ch")
        fu_tone = fc2.selectbox("Tone", ["friendly", "urgent", "professional"], key="gd_tone")
        fu_lang = fc3.selectbox("Language", ["Hinglish", "English", "Hindi"], key="gd_lang")

        if not st.session_state.get("gd_draft_id"):
            if st.button("3️⃣A Draft AI Follow-up Message", type="primary"):
                with st.spinner("Drafting personalized message..."):
                    try:
                        draft = api.draft_followup(
                            lead_id=cur_lead["id"],
                            channel=fu_ch,
                            tone=fu_tone,
                            language=fu_lang,
                        )
                        st.session_state["gd_draft_id"] = draft["id"]
                        st.rerun()
                    except APIError as exc:
                        st.error(str(exc))
        else:
            drafts = api.list_followups(lead_id=cur_lead["id"])
            my_draft = next((d for d in drafts if d["id"] == st.session_state["gd_draft_id"]), None)
            if my_draft:
                edited_msg = st.text_area(
                    "Review & Edit Draft Before Sending (Nothing sends without approval)",
                    value=my_draft["message_body"],
                    height=90,
                    disabled=my_draft["status"] == "Sent",
                )
                if my_draft["status"] != "Sent":
                    if st.button("3️⃣B ✅ Approve & Send (Simulated Demo Mode)", type="primary"):
                        try:
                            api.update_followup_draft(my_draft["id"], message_body=edited_msg)
                            sent = api.approve_followup(my_draft["id"], send_now=True, demo_mode=True)
                            st.session_state["gd_step"] = 4
                            st.success(f"Sent! {sent.get('delivery_note')} Stage auto-moved to Contacted.")
                            st.rerun()
                        except APIError as exc:
                            st.error(str(exc))
                else:
                    st.success(f"✅ Approved & Sent ({my_draft.get('delivery_mode', 'simulated').upper()}) — Lead moved to **{cur_lead['stage']}**.")

# --- STEP 4: SIMULATE REPLY ---
if step_now >= 4 and cur_lead:
    with st.container(border=True):
        st.subheader("Step 4 — Lead Replies & Score Updates Live")
        reply_txt = st.text_input(
            "Simulated Customer Reply",
            value="Namaste! Thanks for the quick message — confirmed for Saturday 11 AM visit/demo!",
        )
        if st.button("4️⃣ 💬 Simulate Lead Reply", type="primary", disabled=step_now > 4):
            try:
                rep = api.simulate_lead_reply(cur_lead["id"], channel="WhatsApp", reply_text=reply_txt)
                st.session_state["gd_reply_res"] = rep
                st.session_state["gd_step"] = 5
                st.rerun()
            except APIError as exc:
                st.error(str(exc))

        if st.session_state.get("gd_reply_res"):
            rep = st.session_state["gd_reply_res"]
            st.success(
                f"Reply logged! Replies count: **{rep['replies_count']}**  •  "
                f"Auto-rescored to **{rep['final_score']}/100 ({rep['score_tier']})**!"
            )

# --- STEP 5: MARK WON ---
if step_now >= 5 and cur_lead:
    with st.container(border=True):
        st.subheader("Step 5 — Close Deal as Won 🏆")
        if st.button("5️⃣ 🏆 Mark Lead as Won", type="primary", disabled=step_now > 5):
            try:
                api.update_lead_stage(
                    cur_lead["id"],
                    stage="Won",
                    note="Closed during Guided Demo walkthrough after fast AI WhatsApp follow-up!",
                )
                st.session_state["gd_step"] = 6
                st.balloons()
                st.rerun()
            except APIError as exc:
                st.error(str(exc))

        if step_now >= 6:
            st.success(f"🏆 **{cur_lead['name']}** is now **Won**! Value added: **{format_inr(cur_lead['budget'])}**.")

# --- STEP 6: DASHBOARD UPDATE ---
if step_now >= 6 and cur_lead:
    with st.container(border=True):
        st.subheader("Step 6 — Live Analytics Dashboard Impact")
        try:
            live_ov = api.get_analytics_overview(refresh=True)
            live_kpis = live_ov["kpis"]
            base_kpis = st.session_state.get("gd_baseline") or live_kpis

            d1, d2, d3, d4 = st.columns(4)
            d1.metric("Total Leads", live_kpis["total_leads"], delta=f"{live_kpis['total_leads'] - base_kpis['total_leads']:+d}")
            d2.metric("Won Deals", live_kpis["won_leads"], delta=f"{live_kpis['won_leads'] - base_kpis['won_leads']:+d}")
            d3.metric(
                "Won Revenue",
                format_inr(live_kpis["won_revenue_inr"]),
                delta=f"+{format_inr(max(0.0, live_kpis['won_revenue_inr'] - base_kpis['won_revenue_inr']))}",
            )
            d4.metric(
                "Follow-ups Sent",
                live_kpis["followups_sent"],
                delta=f"{live_kpis['followups_sent'] - base_kpis['followups_sent']:+d}",
            )

            st.markdown("**Complete Activity Timeline Logged Automatically:**")
            for act in cur_lead.get("activities", [])[:8]:
                ts = act["created_at"][:16].replace("T", " ")
                st.markdown(f"- **`{act['activity_type'].upper()}`** ({ts}): {act['content']}")

            safe_page_link("pages/9_Analytics_Dashboard.py", "Open Full Analytics Dashboard & AI Insights →", icon="📊")
        except APIError as exc:
            st.error(str(exc))
