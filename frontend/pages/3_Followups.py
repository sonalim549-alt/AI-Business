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
    page_title="Follow-ups | AI Business Growth Platform",
    page_icon="💬",
    layout="wide",
)
if render_brand_sidebar() is None:
    st.stop()

CHANNELS = ["WhatsApp", "Email"]
TONES = ["friendly", "professional", "urgent"]
LANGUAGES = ["English", "Hindi", "Hinglish"]


def format_inr(amount: float) -> str:
    if amount >= 1_00_00_000:
        return f"₹{amount / 1_00_00_000:.2f} Cr"
    if amount >= 1_00_000:
        return f"₹{amount / 1_00_000:.1f} L"
    if amount > 0:
        return f"₹{amount:,.0f}"
    return "₹0"


def tier_badge(tier: str | None, score: int | None) -> str:
    icon = {"Hot": "🔥", "Warm": "🌤️", "Cold": "❄️"}.get(tier or "", "•")
    return f"{icon} {score if score is not None else 0} ({tier or '—'})"


def render_draft_review_card(item: dict, demo_mode: bool, key_prefix: str) -> None:
    fid = item["id"]
    due_txt = item["due_at"][:16].replace("T", " ") if item.get("due_at") else "Immediate"
    contact = item.get("lead_email") if item["channel"] == "Email" else item.get("lead_phone")

    with st.container(border=True):
        lead_display = item.get("lead_name") or f"Lead #{item['lead_id']}"
        plan_label = item.get("sequence_label") or f"Step {item['sequence_step']}"
        top_l, top_r = st.columns([2.6, 1.4])
        top_l.markdown(
            f"**{lead_display}** (`Lead #{item['lead_id']}`)  •  "
            f"{tier_badge(item.get('lead_score_tier'), item.get('lead_final_score'))}  •  "
            f"Stage: **{item.get('lead_stage') or '—'}**"
        )
        top_r.caption(
            f"**{item['channel']}** • `{item['status']}` • {item['tone'].title()} / {item['language']}  \n"
            f"Due: `{due_txt}` • Mode: `{item.get('generation_mode') or 'template'}`"
        )
        st.caption(
            f"Plan: **{plan_label}**  |  "
            f"Recipient: `{contact or 'Missing contact'}`"
        )

        subj_val = item.get("subject") or ""
        if item["channel"] == "Email":
            edited_subject = st.text_input(
                "Subject",
                value=subj_val,
                key=f"{key_prefix}_subj_{fid}",
            )
        else:
            edited_subject = None

        edited_body = st.text_area(
            "Message Draft (edit before approving)",
            value=item["message_body"],
            height=105,
            key=f"{key_prefix}_body_{fid}",
        )

        b1, b2, b3, b4 = st.columns([1.3, 1.1, 1.1, 1.0])
        if b1.button(
            "✅ Approve & Send" + (" (Demo)" if demo_mode else " (Live)"),
            key=f"{key_prefix}_send_{fid}",
            type="primary",
            width="stretch",
        ):
            try:
                if edited_body.strip() != item["message_body"].strip() or (
                    edited_subject is not None and edited_subject.strip() != subj_val.strip()
                ):
                    api.update_followup_draft(
                        fid,
                        message_body=edited_body.strip(),
                        subject=edited_subject.strip() if edited_subject is not None else None,
                    )
                sent = api.approve_followup(fid, send_now=True, demo_mode=demo_mode)
                st.success(f"Sent! {sent.get('delivery_note') or ''}")
                st.rerun()
            except APIError as exc:
                st.error(str(exc))

        if b2.button("💾 Save Edits", key=f"{key_prefix}_save_{fid}", width="stretch"):
            try:
                api.update_followup_draft(
                    fid,
                    message_body=edited_body.strip(),
                    subject=edited_subject.strip() if edited_subject is not None else None,
                )
                st.success("Draft updated.")
                st.rerun()
            except APIError as exc:
                st.error(str(exc))

        if item["status"] == "Pending":
            if b3.button("👍 Approve Only", key=f"{key_prefix}_appr_{fid}", width="stretch"):
                try:
                    api.update_followup_draft(
                        fid,
                        message_body=edited_body.strip(),
                        subject=edited_subject.strip() if edited_subject is not None else None,
                    )
                    api.approve_followup(fid, send_now=False, demo_mode=demo_mode)
                    st.info("Marked Approved (not sent yet).")
                    st.rerun()
                except APIError as exc:
                    st.error(str(exc))
        else:
            b3.caption("✅ Approved — ready to send")

        if b4.button("❌ Reject", key=f"{key_prefix}_rej_{fid}", width="stretch"):
            try:
                api.reject_followup(fid, reason="Rejected by user during review.")
                st.warning(f"Draft #{fid} skipped.")
                st.rerun()
            except APIError as exc:
                st.error(str(exc))


# --- Header & Controls ---
st.title("💬 Automated Follow-up Assistant")
st.caption(
    "Human-in-the-loop AI follow-ups in English, Hindi & Hinglish, score-based multi-step sequences "
    "(Hot / Warm / Cold), SMTP/Twilio or Simulated sending, and APScheduler 3-day no-reply reminders."
)

try:
    sys_status = api.get_followup_status()
    leads_res = api.list_leads(limit=300)
    all_leads = sorted(leads_res["items"], key=lambda l: l["final_score"], reverse=True)
except APIError as exc:
    st.error(f"Could not connect to Follow-ups backend: {exc}")
    st.stop()

counts = sys_status["counts"]

# Top Bar: Demo Mode Toggle + Scheduler Controls
ctrl1, ctrl2, ctrl3 = st.columns([1.4, 2.2, 1.2])
demo_mode = ctrl1.toggle(
    "🧪 Demo Mode (Simulated Send)",
    value=bool(sys_status.get("default_demo_mode", True)),
    help="When ON, approved sends are safely simulated & logged without calling SMTP/Twilio.",
)

smtp_state = "Configured" if sys_status["smtp_configured"] else "Simulated"
twilio_state = "Configured" if sys_status["twilio_configured"] else "Simulated"
sched_state = "Running (every 15m)" if sys_status["scheduler_running"] else "Stopped"
ctrl2.info(
    f"**Scheduler (APScheduler):** {sched_state}  •  "
    f"**Email SMTP:** {smtp_state}  •  **WhatsApp Twilio:** {twilio_state}"
)

if ctrl3.button("🔄 Run 3-Day Scan Now", width="stretch"):
    try:
        scan = api.run_reminder_check_now(days_threshold=3)
        st.success(f"Scanned leads: {scan['flagged_count']} flagged as Needs Attention.")
        st.rerun()
    except APIError as exc:
        st.error(str(exc))

# Top KPI Strip
k1, k2, k3, k4 = st.columns(4)
k1.metric("📅 Today's Tasks", counts["today_tasks"])
k2.metric("✍️ Awaiting Approval", counts["awaiting_approval"])
k3.metric("📤 Sent Messages", counts["sent"])
k4.metric("🚨 Needs Attention (3+ Days)", counts["needs_attention"])

# --- AI Draft & Sequence Generator Studio ---
with st.expander("✨ AI Follow-up Draft & Sequence Studio", expanded=True):
    if not all_leads:
        st.info("Add or seed leads first to draft follow-ups.")
    else:
        lead_choices = {
            l["id"]: (
                f"#{l['id']} — {l['name']} | {l['stage']} | "
                f"{tier_badge(l['score_tier'], l['final_score'])} | {l['business_vertical']}"
            )
            for l in all_leads
        }
        g1, g2, g3, g4 = st.columns([2.3, 1.0, 1.0, 1.0])
        selected_lead_id = g1.selectbox(
            "Select Lead",
            options=list(lead_choices.keys()),
            format_func=lambda lid: lead_choices[lid],
            key="studio_lead_select",
        )
        sel_channel = g2.selectbox("Channel", CHANNELS, key="studio_channel")
        sel_tone = g3.selectbox("Tone", TONES, key="studio_tone")
        sel_language = g4.selectbox("Language", LANGUAGES, key="studio_language")

        custom_note = st.text_input(
            "Optional guidance for AI (e.g., 'Mention Sunday scholarship test' or 'Offer 2BHK site visit cab')",
            key="studio_custom_note",
        )

        btn_c1, btn_c2, btn_c3 = st.columns([1.3, 1.7, 2.0])
        if btn_c1.button("✨ Generate Single Draft", type="primary", width="stretch"):
            with st.spinner("Drafting personalized message..."):
                try:
                    draft = api.draft_followup(
                        lead_id=selected_lead_id,
                        channel=sel_channel,
                        tone=sel_tone,
                        language=sel_language,
                        custom_context=custom_note.strip() or None,
                    )
                    st.success(
                        f"Draft #{draft['id']} created for {draft['lead_name']} "
                        f"({draft['channel']}, {draft['tone']}, {draft['language']}) — ready in 'Drafts awaiting approval'."
                    )
                    st.rerun()
                except APIError as exc:
                    st.error(str(exc))

        if btn_c2.button("📅 Auto-Create Score Sequence (Hot/Warm/Cold)", width="stretch"):
            with st.spinner("Building score-tiered multi-step follow-up sequence..."):
                try:
                    seq = api.create_followup_sequence(
                        lead_id=selected_lead_id,
                        channel=sel_channel,
                        tone=sel_tone,
                        language=sel_language,
                        replace_pending=True,
                    )
                    st.success(
                        f"Created {len(seq)}-step sequence for {seq[0]['lead_name']} "
                        f"({seq[0]['lead_score_tier']} plan) — all steps awaiting your approval!"
                    )
                    st.rerun()
                except APIError as exc:
                    st.error(str(exc))

        btn_c3.caption(
            "**Sequence Cadence:** 🔥 Hot = 1 hr → Day 1 → Day 3  |  "
            "🌤️ Warm = Day 1 → Day 4 → Day 7  |  ❄️ Cold = Day 3 → Day 10"
        )

# --- 4 Main Tabs ---
tab_today, tab_drafts, tab_sent, tab_attention = st.tabs(
    [
        f"📅 Today's tasks ({counts['today_tasks']})",
        f"✍️ Drafts awaiting approval ({counts['awaiting_approval']})",
        f"📤 Sent history ({counts['sent']})",
        f"🚨 Needs attention ({counts['needs_attention']})",
    ]
)

# Tab 1: Today's Tasks
with tab_today:
    st.subheader("📅 Today's Follow-up Tasks")
    st.caption("Pending or Approved sequence steps due within the next 24 hours (or overdue). Nothing sends until you approve.")
    try:
        today_items = api.list_followups(due_today=True, limit=100)
    except APIError as exc:
        st.error(str(exc))
        today_items = []

    if not today_items:
        st.success("All caught up for today! Generate a new draft or score sequence above.")
    else:
        for item in today_items:
            render_draft_review_card(item, demo_mode=demo_mode, key_prefix="today")

# Tab 2: Drafts Awaiting Approval
with tab_drafts:
    st.subheader("✍️ Drafts Awaiting Human Approval")
    st.caption("Review, edit, approve & send, or reject/skip every AI-generated message.")
    try:
        pending_items = api.list_followups(status="Pending,Approved", limit=150)
    except APIError as exc:
        st.error(str(exc))
        pending_items = []

    if not pending_items:
        st.info("No drafts waiting for approval right now.")
    else:
        for item in pending_items:
            render_draft_review_card(item, demo_mode=demo_mode, key_prefix="drafts")

# Tab 3: Sent History
with tab_sent:
    st.subheader("📤 Sent & Skipped Follow-up History")
    show_skipped = st.checkbox("Include Rejected / Skipped drafts", value=False)
    statuses = "Sent,Skipped" if show_skipped else "Sent"
    try:
        history_items = api.list_followups(status=statuses, limit=200)
    except APIError as exc:
        st.error(str(exc))
        history_items = []

    if not history_items:
        st.info("No follow-ups sent yet. Approve a draft in the previous tab to log your first send.")
    else:
        hist_df = pd.DataFrame(history_items)
        hist_df["Sent / Updated"] = hist_df.apply(
            lambda r: (r["sent_at"] or r["created_at"] or "")[:16].replace("T", " "),
            axis=1,
        )
        display_df = hist_df[
            [
                "id",
                "lead_name",
                "channel",
                "status",
                "tone",
                "language",
                "delivery_mode",
                "Sent / Updated",
                "message_body",
                "delivery_note",
            ]
        ].rename(
            columns={
                "id": "ID",
                "lead_name": "Lead",
                "channel": "Channel",
                "status": "Status",
                "tone": "Tone",
                "language": "Language",
                "delivery_mode": "Delivery",
                "message_body": "Message",
                "delivery_note": "Delivery Note",
            }
        )
        st.dataframe(display_df, width="stretch", hide_index=True, height=420)

# Tab 4: Needs Attention (3+ Days No Reply)
with tab_attention:
    st.subheader("🚨 Needs Attention — No Reply for 3+ Days")
    st.caption(
        "Flagged automatically by APScheduler. Draft a personalized rescue follow-up or click "
        "**Simulate Lead Reply** to test clearing the reminder and rescoring live."
    )

    try:
        flagged_leads = api.get_needs_attention_leads(limit=100)
    except APIError as exc:
        st.error(str(exc))
        flagged_leads = []

    if not flagged_leads:
        st.success("Zero leads waiting over 3 days without a reply!")
    else:
        for lead in flagged_leads[:25]:
            with st.container(border=True):
                c1, c2, c3 = st.columns([2.4, 1.3, 1.3])
                with c1:
                    st.markdown(
                        f"**{lead['name']}** (`Lead #{lead['id']}`) — "
                        f"**{tier_badge(lead['score_tier'], lead['final_score'])}**  •  "
                        f"Stage: **{lead['stage']}**"
                    )
                    reason_txt = lead.get("attention_reason") or f"Waiting {lead['days_waiting']} days"
                    st.caption(
                        f"⏰ **{reason_txt}**  |  "
                        f"{lead['business_vertical']} • {lead.get('city') or '—'} • "
                        f"Budget: {format_inr(lead['budget'])}"
                    )
                    st.write(f"Need: {lead.get('need') or '—'}  |  Phone: {lead.get('phone') or '—'}")

                with c2:
                    if st.button(
                        "✨ Draft Rescue Follow-up",
                        key=f"rescue_{lead['id']}",
                        type="primary",
                        width="stretch",
                    ):
                        try:
                            draft = api.draft_followup(
                                lead_id=lead["id"],
                                channel=sel_channel,
                                tone="friendly",
                                language=sel_language,
                                custom_context=f"Lead has not replied for {lead['days_waiting']} days; send a warm re-engagement message.",
                            )
                            st.success(f"Rescue draft #{draft['id']} added to 'Drafts awaiting approval'!")
                            st.rerun()
                        except APIError as exc:
                            st.error(str(exc))

                with c3:
                    if st.button(
                        "💬 Simulate Lead Reply",
                        key=f"sim_reply_{lead['id']}",
                        width="stretch",
                    ):
                        try:
                            res = api.simulate_lead_reply(
                                lead_id=lead["id"],
                                channel="WhatsApp",
                                reply_text="Hi! Sorry for the delay — interested and free to talk this weekend.",
                            )
                            st.success(
                                f"{res['message']} (New score: {res['final_score']} - {res['score_tier']})"
                            )
                            st.rerun()
                        except APIError as exc:
                            st.error(str(exc))

        if len(flagged_leads) > 25:
            st.caption(f"Showing top 25 of {len(flagged_leads)} flagged leads sorted by AI score.")
