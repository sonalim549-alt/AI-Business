import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd
import plotly.express as px
import streamlit as st

from frontend.api_client import APIError, api
from frontend.ui_theme import render_brand_sidebar

st.set_page_config(
    page_title="Campaign Generator | AI Business Growth Platform",
    page_icon="📣",
    layout="wide",
)
if render_brand_sidebar() is None:
    st.stop()


def format_inr(amount: float) -> str:
    if amount >= 1_00_00_000:
        return f"₹{amount / 1_00_00_000:.2f} Cr"
    if amount >= 1_00_000:
        return f"₹{amount / 1_00_000:.2f} L"
    return f"₹{amount:,.0f}"


st.title("📣 AI Marketing Campaign Generator")
st.caption(
    "Generate end-to-end Indian SMB campaigns with structured target segments, channel budget splits, "
    "A/B ad copy variants, content timeline, approximate KPI projections, and 1-click Follow-up integration."
)

try:
    profile = api.get_business_profile()
    campaigns = api.list_campaigns()
except APIError as exc:
    st.error(f"Backend unreachable: {exc}")
    st.stop()

st.info(
    f"**Active Brand Context:** {profile['business_name']} ({profile['industry']}, {profile['city']})  •  "
    f"Voice: _{profile['brand_voice']}_"
)

# Campaign Generation Form
with st.expander("✨ Generate New AI Marketing Campaign", expanded=True):
    with st.form("campaign_gen_form"):
        r1c1, r1c2 = st.columns([1.4, 1.4])
        product_in = r1c1.text_input(
            "Product / Offer *",
            value=profile["products_services"].split(",")[0].strip(),
            placeholder="e.g., RERA 3BHK Ready-to-Move Flats / JEE 2027 Foundation Batch",
        )
        goal_in = r1c2.text_input(
            "Campaign Goal *",
            value="Generate 100+ qualified site visit / demo bookings",
        )

        r2c1, r2c2, r2c3 = st.columns([1.0, 1.0, 1.8])
        budget_in = r2c1.number_input("Total Budget (₹ INR) *", min_value=5000.0, value=100000.0, step=10000.0)
        duration_in = r2c2.selectbox("Duration", ["2 Weeks", "4 Weeks", "6 Weeks", "8 Weeks", "30 Days"], index=1)
        audience_in = r2c3.text_input("Target Audience *", value=profile["target_audience"])

        if st.form_submit_button("🚀 Generate Full Campaign Plan", type="primary", width="stretch"):
            with st.spinner("Generating validated structured campaign blueprint..."):
                try:
                    created = api.generate_campaign(
                        {
                            "product": product_in.strip(),
                            "goal": goal_in.strip(),
                            "budget": float(budget_in),
                            "duration": duration_in,
                            "target_audience": audience_in.strip(),
                        }
                    )
                    st.session_state["selected_campaign_id"] = created["id"]
                    st.success(f"Generated & saved campaign: **{created['name']}** (`{created.get('generation_mode')}`)!")
                    st.rerun()
                except APIError as exc:
                    st.error(str(exc))

campaigns = api.list_campaigns()
if not campaigns:
    st.info("No campaigns saved yet. Use the form above to generate your first AI campaign!")
    st.stop()

st.divider()

# Campaign Selector
camp_map = {
    c["id"]: f"#{c['id']} — {c['name']} ({format_inr(c['budget'])} • {c['duration']} • {c['status']})"
    for c in campaigns
}
c_ids = list(camp_map.keys())
sel_default = st.session_state.get("selected_campaign_id")
sel_idx = c_ids.index(sel_default) if sel_default in c_ids else 0

sel_cid = st.selectbox(
    "View Saved Campaign",
    options=c_ids,
    index=sel_idx,
    format_func=lambda cid: camp_map[cid],
)
camp = next(c for c in campaigns if c["id"] == sel_cid)

# Header + Status Control + Bridge to Follow-ups
h1, h2 = st.columns([2.4, 1.2])
with h1:
    st.markdown(f"## 🎯 {camp['name']}")
    st.caption(
        f"Product: **{camp['product']}**  •  Goal: **{camp['goal']}**  •  "
        f"Budget: **{format_inr(camp['budget'])}**  •  Duration: **{camp['duration']}**  •  "
        f"Status: `{camp['status']}`"
    )
with h2:
    new_stat = st.selectbox(
        "Campaign Status",
        ["Draft", "Active", "Completed"],
        index=["Draft", "Active", "Completed"].index(camp["status"])
        if camp["status"] in ("Draft", "Active", "Completed")
        else 0,
        key=f"camp_stat_{camp['id']}",
    )
    if new_stat != camp["status"]:
        api.update_campaign_status(camp["id"], new_stat)
        st.rerun()

# Core Messaging + Key Messages
st.info(f"**Core Messaging:** {camp['core_messaging']}")
if camp.get("key_messages"):
    st.markdown("**Key Messaging Pillars:**")
    for km in camp["key_messages"]:
        st.markdown(f"- {km}")

# Target Segments + Channel Budget Split
seg_col, chan_col = st.columns([1.1, 1.2])

with seg_col:
    st.subheader("👥 Target Segments")
    segments = camp.get("target_segments") or []
    if segments:
        for seg in segments:
            with st.container(border=True):
                st.markdown(f"**{seg.get('segment_name', 'Segment')}**")
                st.write(seg.get("description", ""))
                st.caption(f"Hook Angle: _{seg.get('hook_angle', '')}_")
    else:
        st.write(camp["target_audience"])

with chan_col:
    st.subheader("💰 Channels & Budget Split")
    channels = camp.get("recommended_channels") or []
    if channels:
        ch_df = pd.DataFrame(channels)
        fig = px.pie(
            ch_df,
            names="channel",
            values="amount_inr",
            hole=0.45,
            title=f"Budget Allocation ({format_inr(camp['budget'])})",
        )
        fig.update_layout(height=280, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig, width="stretch")
        for ch in channels:
            st.markdown(
                f"- **{ch['channel']}** — **{ch.get('budget_share_pct', 0)}%** "
                f"({format_inr(float(ch.get('amount_inr', 0)))}): {ch.get('rationale', '')}"
            )

# A/B Ad Copy Variants
st.subheader("🧪 A/B Ad Copy Variants")
ab = camp.get("ab_ad_copy") or {}
va = ab.get("variant_a") or {}
vb = ab.get("variant_b") or {}

ab1, ab2 = st.columns(2)
with ab1:
    with st.container(border=True):
        st.markdown("### Variant A")
        if va.get("angle"):
            st.caption(f"Angle: {va['angle']}")
        st.markdown(f"**Headline:** {va.get('headline', '—')}")
        st.write(va.get("body", "—"))
        st.markdown(f"**CTA Button:** `{va.get('cta', 'Learn More')}`")

with ab2:
    with st.container(border=True):
        st.markdown("### Variant B")
        if vb.get("angle"):
            st.caption(f"Angle: {vb['angle']}")
        st.markdown(f"**Headline:** {vb.get('headline', '—')}")
        st.write(vb.get("body", "—"))
        st.markdown(f"**CTA Button:** `{vb.get('cta', 'Contact Us')}`")

# Content & Execution Timeline
st.subheader("📆 Content & Execution Timeline")
timeline = camp.get("timeline") or []
if timeline:
    t_cols = st.columns(min(4, len(timeline)))
    for i, wk in enumerate(timeline):
        with t_cols[i % len(t_cols)]:
            with st.container(border=True):
                st.markdown(f"**{wk.get('week', f'Phase {i + 1}')}**")
                st.write(wk.get("focus", ""))
                for d in wk.get("deliverables", []):
                    st.caption(f"• {d}")

# KPIs & Expected Results (with clear approximate disclaimer)
st.subheader("📊 KPIs & Expected Results")
kpis = camp.get("kpis_expected") or {}
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Est. Impressions", f"{kpis.get('estimated_impressions', camp['simulated_impressions']):,}")
k2.metric("Est. Clicks", f"{kpis.get('estimated_clicks', camp['simulated_clicks']):,}")
k3.metric("Est. Leads", f"{kpis.get('estimated_leads', '—')}")
cpl_val = kpis.get("estimated_cpl_inr")
k4.metric("Est. CPL", f"₹{cpl_val:,.0f}" if cpl_val else "—")
k5.metric("Est. Conversions", f"{kpis.get('estimated_conversions', camp['simulated_conversions']):,}")

if kpis.get("primary_kpis"):
    st.markdown("**Primary KPIs to Track:** " + "  •  ".join(kpis["primary_kpis"]))

st.warning(
    "⚠️ **Disclaimer:** "
    + kpis.get(
        "disclaimer",
        "All projected impressions, clicks, CPL, leads, and conversions are approximate estimates based on typical Indian SMB benchmarks and are not guaranteed results.",
    )
)

# Bridge to Follow-up Module
st.divider()
st.subheader("🔗 Activate Campaign Follow-ups")
st.caption("Draft personalized follow-ups for matching active leads and send them to the Follow-ups approval queue.")

fc1, fc2, fc3, fc4 = st.columns([1.0, 1.0, 1.0, 1.0])
fu_channel = fc1.selectbox("Channel", ["WhatsApp", "Email"], key="camp_fu_ch")
fu_tone = fc2.selectbox("Tone", ["friendly", "professional", "urgent"], key="camp_fu_tone")
fu_lang = fc3.selectbox("Language", ["Hinglish", "English", "Hindi"], key="camp_fu_lang")
fu_count = fc4.number_input("Top Matching Leads", min_value=1, max_value=15, value=5, step=1)

btn_fu, link_fu = st.columns([1.6, 1.4])
if btn_fu.button("💬 Create follow-up for this campaign's leads", type="primary", width="stretch"):
    with st.spinner("Drafting campaign follow-ups for top matching leads..."):
        try:
            bridge = api.create_campaign_followups(
                campaign_id=camp["id"],
                channel=fu_channel,
                tone=fu_tone,
                language=fu_lang,
                max_leads=int(fu_count),
            )
            st.success(bridge["message"])
            st.dataframe(pd.DataFrame(bridge["drafts"]), width="stretch", hide_index=True)
        except APIError as exc:
            st.error(str(exc))

with link_fu:
    try:
        st.page_link(
            "pages/3_Followups.py",
            label="Open Follow-ups Module to Review & Approve →",
            icon="💬",
            width="stretch",
        )
    except Exception:
        st.info("Open **Followups** from the sidebar to review & approve drafted messages.")
