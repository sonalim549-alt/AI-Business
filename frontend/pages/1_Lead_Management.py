import io
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd
import streamlit as st

from frontend.api_client import APIError, api
from frontend.ui_theme import render_brand_sidebar

st.set_page_config(
    page_title="Lead Management | AI Business Growth Platform",
    page_icon="📋",
    layout="wide",
)
if render_brand_sidebar() is None:
    st.stop()

STAGES = ["New", "Contacted", "Qualified", "Won", "Lost"]
URGENCIES = ["High", "Medium", "Low"]
VERTICALS = ["Real Estate", "Coaching Institute"]
DEFAULT_SOURCES = [
    "WhatsApp",
    "Website",
    "Instagram",
    "Google Ads",
    "Facebook Ads",
    "Referral",
    "Walk-in",
    "Justdial",
    "Cold Email",
    "CSV",
]

SAMPLE_MESSAGES = {
    "Real Estate (WhatsApp)": (
        "Namaste, my name is Rohan Kulkarni. Saw your 3BHK gated society project in Baner, Pune. "
        "Looking for a ready-to-move 3BHK flat around 1.15 Cr, home loan already pre-approved. "
        "Please call me urgently on +91 98234-55112 to schedule a site visit this weekend."
    ),
    "Coaching Institute (Email)": (
        "Hi Admissions Team,\n"
        "I am Meenakshi Sharma from Jaipur (meenakshi.sharma99@gmail.com, +91 97841-22334). "
        "Looking for a 2-year NEET classroom foundation batch for my son entering Class 11. "
        "Our fee budget is around 1.2 lakh. Can we book a demo class tomorrow?"
    ),
}

SAMPLE_CSV = """name,email,phone,city,business_vertical,source,stage,budget,urgency,need
Aarav Joshi,aarav.joshi.demo1@gmail.com,+91 98111-22334,Pune,Real Estate,WhatsApp,New,8500000,High,3BHK Ready-to-Move Flat in Wakad
Sneha Verma,sneha.verma.demo2@gmail.com,+91 98222-33445,Kota,Coaching Institute,Referral,Contacted,135000,High,2-Year JEE Classroom Batch
Aarav Joshi Duplicate,aarav.joshi.demo1@gmail.com,+91 99000-11111,Pune,Real Estate,Instagram,New,8000000,Medium,Duplicate email test row
Karan Malhotra,karan.malhotra.demo3@outlook.com,+91 98333-44556,Bengaluru,Real Estate,Google Ads,Qualified,12000000,Medium,3BHK Flat in Whitefield
Ritu Kapoor,ritu.kapoor.demo4@gmail.com,+91 98333-44556,Delhi NCR,Coaching Institute,Website,New,95000,Low,Duplicate phone test row
"""


def format_inr(amount: float) -> str:
    if amount >= 1_00_00_000:
        return f"₹{amount / 1_00_00_000:.2f} Cr"
    if amount >= 1_00_000:
        return f"₹{amount / 1_00_000:.1f} L"
    if amount > 0:
        return f"₹{amount:,.0f}"
    return "₹0"


def tier_badge(tier: str, score: int) -> str:
    icon = {"Hot": "🔥", "Warm": "🌤️", "Cold": "❄️"}.get(tier, "•")
    return f"{icon} {score} ({tier})"


def show_lead_inspector(leads: list[dict], sources: list[str]) -> None:
    st.divider()
    st.subheader("🔎 Lead Inspector — Move Stage, Edit, Notes & Delete")

    if not leads:
        st.info("No leads match the current filters.")
        return

    lead_options = {
        l["id"]: f"#{l['id']} — {l['name']} | {l['stage']} | {tier_badge(l['score_tier'], l['final_score'])}"
        for l in leads
    }
    ids = list(lead_options.keys())
    default_id = st.session_state.get("selected_lead_id")
    default_index = ids.index(default_id) if default_id in ids else 0

    selected_id = st.selectbox(
        "Select a lead to inspect or update",
        options=ids,
        index=default_index,
        format_func=lambda lid: lead_options[lid],
        key="inspector_lead_select",
    )
    st.session_state["selected_lead_id"] = selected_id

    try:
        lead = api.get_lead(selected_id)
    except APIError as exc:
        st.error(str(exc))
        return

    info_col, action_col = st.columns([1.3, 1.0])

    with info_col:
        st.markdown(f"### {lead['name']} (`#{lead['id']}`)")
        st.caption(
            f"{lead['business_vertical']} • {lead.get('city') or 'City N/A'} • "
            f"Source: **{lead['source']}** • Score: **{tier_badge(lead['score_tier'], lead['final_score'])}**"
        )
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Stage", lead["stage"])
        m2.metric("Budget", format_inr(lead["budget"]))
        m3.metric("Urgency", lead["urgency"])
        m4.metric("Final Score", tier_badge(lead["score_tier"], lead["final_score"]))

        resp_txt = (
            f"{lead['response_time_hours']:.1f}h"
            if lead.get("response_time_hours") is not None
            else "No reply"
        )
        st.info(
            f"**AI Score Reason:** {lead.get('score_reason') or 'Not scored yet'}  \n"
            f"Rules: **{lead['rules_score']}/100**  •  ML Model: **{lead['ml_score']}/100**  •  "
            f"Opens: **{lead.get('email_opens', 0)}** | Visits: **{lead.get('site_visits', 0)}** | "
            f"Replies: **{lead.get('replies_count', 0)}** | Response: **{resp_txt}**"
        )

        st.write(f"**Phone:** {lead.get('phone') or '—'}  |  **Email:** {lead.get('email') or '—'}")
        st.write(f"**Need:** {lead.get('need') or '—'}")
        if lead.get("raw_message"):
            with st.expander("Original Inquiry Message"):
                st.write(lead["raw_message"])

        # Activity Timeline
        st.markdown("#### Activity & Notes Timeline")
        activities = lead.get("activities", [])
        if activities:
            for act in activities[:10]:
                ts = act["created_at"][:16].replace("T", " ")
                st.markdown(f"- **`{act['activity_type'].upper()}`** ({ts}): {act['content']}")
        else:
            st.caption("No activity logged yet. Add a note or move the stage on the right.")

    with action_col:
        # 1. Move Stage
        with st.container(border=True):
            st.markdown("**Move Stage**")
            with st.form(f"stage_form_{lead['id']}"):
                new_stage = st.selectbox(
                    "New Stage",
                    STAGES,
                    index=STAGES.index(lead["stage"]) if lead["stage"] in STAGES else 0,
                )
                stage_note = st.text_input("Optional note for stage change", placeholder="e.g., Site visit scheduled for Sunday")
                if st.form_submit_button("Update Stage", type="primary", width="stretch"):
                    try:
                        api.update_lead_stage(lead["id"], new_stage, stage_note or None)
                        st.success(f"Moved {lead['name']} to {new_stage}.")
                        st.rerun()
                    except APIError as exc:
                        st.error(str(exc))

        # 2. Log Note / Activity
        with st.container(border=True):
            st.markdown("**Log Note / Activity**")
            with st.form(f"activity_form_{lead['id']}", clear_on_submit=True):
                act_type = st.selectbox(
                    "Activity Type",
                    ["note", "call", "whatsapp", "email", "meeting"],
                )
                act_text = st.text_area(
                    "Details",
                    height=80,
                    placeholder="e.g., Spoke on call; shared RERA brochure and fee structure.",
                )
                if st.form_submit_button("Log Activity", width="stretch"):
                    if not act_text.strip():
                        st.warning("Please enter a note before saving.")
                    else:
                        try:
                            api.add_lead_activity(lead["id"], act_type, act_text.strip())
                            st.success("Activity logged.")
                            st.rerun()
                        except APIError as exc:
                            st.error(str(exc))

        # 3. Edit & Delete
        with st.expander("✏️ Edit Lead Details"):
            with st.form(f"edit_lead_{lead['id']}"):
                e_name = st.text_input("Name", value=lead["name"])
                e_phone = st.text_input("Phone", value=lead.get("phone") or "")
                e_email = st.text_input("Email", value=lead.get("email") or "")
                e_city = st.text_input("City", value=lead.get("city") or "")
                e_company = st.text_input("Profile / Company", value=lead.get("company") or "")
                e_vertical = st.selectbox(
                    "Business Vertical",
                    VERTICALS,
                    index=VERTICALS.index(lead["business_vertical"])
                    if lead["business_vertical"] in VERTICALS
                    else 0,
                )
                source_choices = sorted(set(DEFAULT_SOURCES + sources + [lead["source"]]))
                e_source = st.selectbox("Source", source_choices, index=source_choices.index(lead["source"]))
                e_urgency = st.selectbox(
                    "Urgency",
                    URGENCIES,
                    index=URGENCIES.index(lead["urgency"]) if lead["urgency"] in URGENCIES else 1,
                )
                e_budget = st.number_input("Budget (₹ INR)", min_value=0.0, value=float(lead["budget"]), step=10000.0)
                e_need = st.text_area("Need", value=lead.get("need") or "", height=70)
                eg1, eg2, eg3 = st.columns(3)
                e_opens = eg1.number_input("Email Opens", min_value=0, value=int(lead.get("email_opens", 0)), step=1)
                e_visits = eg2.number_input("Site/Demo Visits", min_value=0, value=int(lead.get("site_visits", 0)), step=1)
                e_replies = eg3.number_input("Replies", min_value=0, value=int(lead.get("replies_count", 0)), step=1)
                e_resp = st.number_input(
                    "Response Time (hours, 0 = no reply)",
                    min_value=0.0,
                    value=float(lead.get("response_time_hours") or 0.0),
                    step=0.5,
                )

                if st.form_submit_button("Save Changes (Auto-Rescores)", type="primary", width="stretch"):
                    try:
                        api.update_lead(
                            lead["id"],
                            {
                                "name": e_name,
                                "phone": e_phone or None,
                                "email": e_email or None,
                                "city": e_city or None,
                                "company": e_company or None,
                                "business_vertical": e_vertical,
                                "source": e_source,
                                "urgency": e_urgency,
                                "budget": e_budget,
                                "need": e_need or None,
                                "email_opens": int(e_opens),
                                "site_visits": int(e_visits),
                                "replies_count": int(e_replies),
                                "response_time_hours": float(e_resp) if e_resp > 0 else None,
                            },
                        )
                        st.success("Lead updated and rescored automatically.")
                        st.rerun()
                    except APIError as exc:
                        st.error(str(exc))

        with st.expander("🗑️ Delete Lead"):
            confirm_del = st.checkbox(f"Confirm permanent delete of #{lead['id']} ({lead['name']})", key=f"del_chk_{lead['id']}")
            if st.button("Delete Lead", type="secondary", disabled=not confirm_del, width="stretch"):
                try:
                    api.delete_lead(lead["id"])
                    st.session_state.pop("selected_lead_id", None)
                    st.success(f"Deleted lead #{lead['id']}.")
                    st.rerun()
                except APIError as exc:
                    st.error(str(exc))


def render_kanban(leads: list[dict], max_per_col: int) -> None:
    cols = st.columns(len(STAGES))
    by_stage = {stage: [] for stage in STAGES}
    for lead in leads:
        if lead["stage"] in by_stage:
            by_stage[lead["stage"]].append(lead)

    for idx, stage in enumerate(STAGES):
        stage_leads = by_stage[stage]
        with cols[idx]:
            st.markdown(f"#### {stage} ({len(stage_leads)})")
            if not stage_leads:
                st.caption("No leads in this stage.")
                continue

            for lead in stage_leads[:max_per_col]:
                with st.container(border=True):
                    st.markdown(f"**{lead['name']}** `#{lead['id']}`")
                    st.caption(
                        f"{tier_badge(lead['score_tier'], lead['final_score'])} • {format_inr(lead['budget'])}"
                    )
                    st.caption(
                        f"{lead['business_vertical']} | {lead.get('city') or '—'} | {lead['source']}"
                    )
                    if lead.get("need"):
                        need_short = lead["need"][:55] + ("..." if len(lead["need"]) > 55 else "")
                        st.write(f"_{need_short}_")

                    b1, b2, b3 = st.columns([1, 1, 1.4])
                    if idx > 0:
                        if b1.button("◀", key=f"prev_{lead['id']}", help=f"Move to {STAGES[idx - 1]}", width="stretch"):
                            try:
                                api.update_lead_stage(lead["id"], STAGES[idx - 1])
                                st.rerun()
                            except APIError as exc:
                                st.error(str(exc))
                    if idx < len(STAGES) - 1:
                        if b2.button("▶", key=f"next_{lead['id']}", help=f"Move to {STAGES[idx + 1]}", width="stretch"):
                            try:
                                api.update_lead_stage(lead["id"], STAGES[idx + 1])
                                st.rerun()
                            except APIError as exc:
                                st.error(str(exc))
                    if b3.button("Open", key=f"open_{lead['id']}", width="stretch"):
                        st.session_state["selected_lead_id"] = lead["id"]
                        st.rerun()

            if len(stage_leads) > max_per_col:
                st.caption(f"+ {len(stage_leads) - max_per_col} more (adjust card limit or filter)")


# --- Page Header ---
st.title("📋 Intelligent Lead Management")
st.caption("Search, filter, manage Kanban pipeline, import CSVs with duplicate detection, and extract leads from WhatsApp/email messages.")

try:
    meta = api.get_leads_meta()
except APIError as exc:
    st.error(f"Backend API unavailable: {exc}")
    st.stop()

sources = meta.get("sources", DEFAULT_SOURCES)
stage_counts = meta.get("stage_counts", {})

# Top Stage Summary Strip
k_cols = st.columns(5)
for i, stage in enumerate(STAGES):
    k_cols[i].metric(stage, stage_counts.get(stage, 0))

tab_board, tab_extract, tab_add, tab_csv = st.tabs(
    [
        "📊 Leads (Table & Kanban)",
        "✨ Paste Message (AI Extract)",
        "➕ Add Lead",
        "📥 Bulk CSV Import",
    ]
)

# --- Tab 1: Table & Kanban ---
with tab_board:
    f1, f2, f3, f4, f5 = st.columns([2.0, 1.0, 1.0, 1.0, 1.1])
    search_q = f1.text_input("Search", placeholder="Name, phone, email, city, need...")
    stage_f = f2.selectbox("Stage", ["All"] + STAGES)
    source_f = f3.selectbox("Source", ["All"] + sources)
    tier_f = f4.selectbox("Score Tier", ["All", "Hot", "Warm", "Cold"])
    vertical_f = f5.selectbox("Vertical", ["All"] + VERTICALS)

    v1, v2, v3 = st.columns([1.4, 1.6, 1.0])
    view_mode = v1.radio("Display Mode", ["Table View", "Kanban Board"], horizontal=True)
    score_range = v2.slider("Score Range", 0, 100, (0, 100))
    kanban_limit = v3.number_input("Kanban cards / col", min_value=5, max_value=50, value=10, step=5)

    try:
        res = api.list_leads(
            search=search_q or None,
            stage=stage_f,
            source=source_f,
            score_tier=tier_f,
            business_vertical=vertical_f,
            min_score=score_range[0],
            max_score=score_range[1],
            limit=300,
        )
        leads = res["items"]
        total_matching = res["total"]
    except APIError as exc:
        st.error(str(exc))
        st.stop()

    hot_count = sum(1 for l in leads if l["score_tier"] == "Hot")
    total_pipeline = sum(l["budget"] for l in leads if l["stage"] not in ("Lost",))
    st.caption(
        f"Showing **{len(leads)}** of **{total_matching}** matching leads  •  "
        f"🔥 Hot: **{hot_count}**  •  Active Pipeline Value: **{format_inr(total_pipeline)}**"
    )

    if view_mode == "Table View":
        if leads:
            df = pd.DataFrame(leads)
            df["Budget"] = df["budget"].apply(format_inr)
            df["Score"] = df.apply(lambda r: tier_badge(r["score_tier"], r["final_score"]), axis=1)
            table_df = df[
                [
                    "id",
                    "name",
                    "business_vertical",
                    "city",
                    "stage",
                    "Score",
                    "score_reason",
                    "Budget",
                    "urgency",
                    "source",
                    "phone",
                ]
            ].rename(
                columns={
                    "id": "ID",
                    "name": "Name",
                    "business_vertical": "Vertical",
                    "city": "City",
                    "stage": "Stage",
                    "score_reason": "Why This Score",
                    "urgency": "Urgency",
                    "source": "Source",
                    "phone": "Phone",
                }
            )
            st.dataframe(table_df, width="stretch", hide_index=True, height=400)
        else:
            st.info("No leads match your filters.")
    else:
        render_kanban(leads, max_per_col=int(kanban_limit))

    show_lead_inspector(leads, sources)

# --- Tab 2: Paste Message (AI Extract) ---
with tab_extract:
    st.subheader("✨ Paste a WhatsApp or Email Inquiry")
    st.caption("AI extracts name, phone, budget (INR), need, urgency, city & vertical, and automatically creates the lead.")

    s_col1, s_col2 = st.columns(2)
    if s_col1.button("Load Sample Real Estate WhatsApp", width="stretch"):
        st.session_state["paste_msg_text"] = SAMPLE_MESSAGES["Real Estate (WhatsApp)"]
        st.session_state["paste_msg_source"] = "WhatsApp"
    if s_col2.button("Load Sample Coaching Email", width="stretch"):
        st.session_state["paste_msg_text"] = SAMPLE_MESSAGES["Coaching Institute (Email)"]
        st.session_state["paste_msg_source"] = "Website"

    with st.form("extract_message_form"):
        raw_msg = st.text_area(
            "Raw Customer Message",
            value=st.session_state.get("paste_msg_text", ""),
            height=150,
            placeholder="Paste raw WhatsApp chat, website form message, or email inquiry here...",
        )
        ec1, ec2 = st.columns(2)
        src_default = st.session_state.get("paste_msg_source", "WhatsApp")
        msg_source = ec1.selectbox(
            "Message Channel / Source",
            DEFAULT_SOURCES,
            index=DEFAULT_SOURCES.index(src_default) if src_default in DEFAULT_SOURCES else 0,
        )
        allow_dup = ec2.checkbox("Allow creating even if phone/email matches an existing lead", value=False)
        submitted_extract = st.form_submit_button("✨ Extract & Auto-Create Lead", type="primary", width="stretch")

    if submitted_extract:
        if len(raw_msg.strip()) < 5:
            st.warning("Please paste a message with at least 5 characters.")
        else:
            with st.spinner("Extracting structured fields and creating lead..."):
                try:
                    result = api.extract_and_create_lead(
                        raw_message=raw_msg.strip(),
                        source=msg_source,
                        auto_create=True,
                        allow_duplicate=allow_dup,
                    )
                    if result["created"]:
                        st.success(result["message"])
                    elif result["duplicate_found"]:
                        st.warning(result["message"])
                    else:
                        st.info(result["message"])

                    st.caption(f"Extraction engine: `{result['extraction_mode']}`")
                    ext = result["extracted"]
                    r1, r2, r3, r4, r5 = st.columns(5)
                    r1.metric("Name", ext.get("name") or "—")
                    r2.metric("Phone", ext.get("phone") or "—")
                    r3.metric("Budget", format_inr(float(ext.get("budget") or 0)))
                    r4.metric("Urgency", ext.get("urgency") or "—")
                    r5.metric("Vertical", ext.get("business_vertical") or "—")
                    st.write(f"**Extracted Need:** {ext.get('need') or '—'}  |  **City:** {ext.get('city') or '—'}  |  **Email:** {ext.get('email') or '—'}")
                except APIError as exc:
                    st.error(str(exc))

# --- Tab 3: Add Lead ---
with tab_add:
    st.subheader("➕ Add New Lead Manually")
    with st.form("add_lead_form", clear_on_submit=True):
        a1, a2 = st.columns(2)
        name = a1.text_input("Full Name *", placeholder="e.g., Priya Nair")
        phone = a2.text_input("Phone", placeholder="e.g., +91 98765-43210")

        a3, a4 = st.columns(2)
        email = a3.text_input("Email", placeholder="e.g., priya.nair@gmail.com")
        city = a4.text_input("City", placeholder="e.g., Bengaluru / Pune / Kota")

        a5, a6, a7 = st.columns(3)
        vertical = a5.selectbox("Business Vertical", VERTICALS)
        source = a6.selectbox("Lead Source", sorted(set(DEFAULT_SOURCES + sources)))
        stage = a7.selectbox("Initial Stage", STAGES)

        a8, a9, a10 = st.columns(3)
        budget = a8.number_input("Budget (₹ INR)", min_value=0.0, value=0.0, step=25000.0)
        urgency = a9.selectbox("Urgency", URGENCIES, index=1)
        company = a10.text_input("Profile / Company", placeholder="e.g., Parent (Class 11) / IT Professional")

        need = st.text_input("Need / Requirement", placeholder="e.g., 3BHK flat in Whitefield or 2-Year NEET Batch")
        raw_message = st.text_area("Initial Inquiry Notes (optional)", height=80)
        allow_dup_manual = st.checkbox("Allow duplicate email/phone", value=False)

        if st.form_submit_button("Create Lead", type="primary", width="stretch"):
            if not name.strip():
                st.warning("Full Name is required.")
            else:
                try:
                    created = api.create_lead(
                        {
                            "name": name.strip(),
                            "phone": phone.strip() or None,
                            "email": email.strip() or None,
                            "city": city.strip() or None,
                            "company": company.strip() or None,
                            "business_vertical": vertical,
                            "source": source,
                            "stage": stage,
                            "budget": budget,
                            "urgency": urgency,
                            "need": need.strip() or None,
                            "raw_message": raw_message.strip() or None,
                            "allow_duplicate": allow_dup_manual,
                        }
                    )
                    st.success(
                        f"Created Lead #{created['id']} ({created['name']}) — "
                        f"Score: {tier_badge(created['score_tier'], created['final_score'])}"
                    )
                except APIError as exc:
                    st.error(str(exc))

# --- Tab 4: Bulk CSV Import ---
with tab_csv:
    st.subheader("📥 Bulk CSV Import with Duplicate Detection")
    st.caption(
        "Required column: `name`. Optional: `email`, `phone`, `city`, `business_vertical`, `source`, `stage`, `budget`, `urgency`, `need`, `company`. "
        "Duplicates are automatically skipped by normalized email or 10-digit phone number."
    )

    st.download_button(
        "⬇️ Download Sample CSV (includes 2 duplicate test rows)",
        data=SAMPLE_CSV.encode("utf-8"),
        file_name="sample_indian_smb_leads.csv",
        mime="text/csv",
    )

    uploaded = st.file_uploader("Upload Leads CSV", type=["csv"])
    if uploaded is not None:
        raw_bytes = uploaded.getvalue()
        try:
            preview_df = pd.read_csv(io.BytesIO(raw_bytes))
            st.markdown(f"**Preview ({len(preview_df)} rows):**")
            st.dataframe(preview_df.head(10), width="stretch", hide_index=True)
        except Exception as exc:
            st.error(f"Could not preview CSV: {exc}")

        if st.button("Import Leads Now", type="primary"):
            with st.spinner("Importing leads and checking duplicates..."):
                try:
                    report = api.import_leads_csv(uploaded.name, raw_bytes)
                    rc1, rc2, rc3, rc4 = st.columns(4)
                    rc1.metric("Total Rows", report["total_rows"])
                    rc2.metric("Created", report["created_count"])
                    rc3.metric("Skipped Duplicates", report["skipped_duplicates_count"])
                    rc4.metric("Errors", report["error_count"])

                    if report["created_count"] > 0:
                        st.success(f"Imported {report['created_count']} new leads!")
                    if report["duplicates"]:
                        st.warning("Duplicate rows skipped:")
                        st.dataframe(pd.DataFrame(report["duplicates"]), width="stretch", hide_index=True)
                    if report["errors"]:
                        st.error("Rows with errors:")
                        st.dataframe(pd.DataFrame(report["errors"]), width="stretch", hide_index=True)
                except APIError as exc:
                    st.error(str(exc))
