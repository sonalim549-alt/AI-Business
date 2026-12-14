import sys
from datetime import date, timedelta
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from frontend.api_client import APIError, api
from frontend.ui_theme import render_brand_sidebar

st.set_page_config(
    page_title="Analytics Dashboard | AI Business Growth Platform",
    page_icon="📊",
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


@st.cache_data(ttl=60, show_spinner=False)
def fetch_overview_cached(
    start_date: str,
    end_date: str,
    source: str,
    campaign_id: int | None,
    score_tier: str,
    granularity: str,
) -> dict:
    return api.get_analytics_overview(
        start_date=start_date,
        end_date=end_date,
        source=source,
        campaign_id=campaign_id,
        score_tier=score_tier,
        granularity=granularity,
    )


@st.cache_data(ttl=120, show_spinner=False)
def fetch_insights_cached(
    start_date: str,
    end_date: str,
    source: str,
    campaign_id: int | None,
    score_tier: str,
    custom_question: str,
    nonce: int,
) -> dict:
    _ = nonce  # cache-buster for manual Refresh button
    return api.get_analytics_ai_insights(
        start_date=start_date,
        end_date=end_date,
        source=source,
        campaign_id=campaign_id,
        score_tier=score_tier,
        custom_question=custom_question or None,
    )


st.title("📊 Business Analytics Dashboard & AI Insights")
st.caption(
    "Real-time funnel, channel ROI, lead score distribution, 6-month trends, campaign & follow-up performance, "
    "privacy-safe AI Insights, and 1-click CSV / PDF executive exports."
)

# Bootstrap filter options cleanly
today = date.today()
default_start = today - timedelta(days=180)

try:
    base_meta = fetch_overview_cached(
        start_date=default_start.isoformat(),
        end_date=today.isoformat(),
        source="All",
        campaign_id=None,
        score_tier="All",
        granularity="weekly",
    )
except APIError as exc:
    st.error(f"Could not load analytics from backend: {exc}")
    st.stop()

filter_opts = base_meta["filter_options"]
sources_list = ["All"] + filter_opts["sources"]
campaign_options = [(None, "All Campaigns")] + [
    (c["id"], f"#{c['id']} — {c['name'][:42]}") for c in filter_opts["campaigns"]
]

# --- Filter Bar ---
with st.container(border=True):
    p_col1, p_col2, p_col3, p_col4 = st.columns([1.0, 1.0, 1.0, 2.0])
    if p_col1.button("Last 30 Days", width="stretch"):
        st.session_state["an_start"] = today - timedelta(days=30)
        st.session_state["an_end"] = today
    if p_col2.button("Last 90 Days", width="stretch"):
        st.session_state["an_start"] = today - timedelta(days=90)
        st.session_state["an_end"] = today
    if p_col3.button("Last 6 Months", width="stretch"):
        st.session_state["an_start"] = today - timedelta(days=180)
        st.session_state["an_end"] = today
    if p_col4.button("🔄 Refresh Cached Data", width="stretch"):
        fetch_overview_cached.clear()
        fetch_insights_cached.clear()
        api.get_analytics_overview(refresh=True)
        st.rerun()

    f1, f2, f3, f4, f5, f6 = st.columns([1.0, 1.0, 1.1, 1.5, 1.0, 0.9])
    start_dt = f1.date_input("Start Date", value=st.session_state.get("an_start", default_start))
    end_dt = f2.date_input("End Date", value=st.session_state.get("an_end", today))
    if start_dt > end_dt:
        start_dt, end_dt = end_dt, start_dt
    sel_source = f3.selectbox("Source", sources_list)
    sel_camp_tuple = f4.selectbox(
        "Campaign",
        options=campaign_options,
        format_func=lambda x: x[1],
    )
    sel_camp_id = sel_camp_tuple[0]
    sel_tier = f5.selectbox("Score Label", ["All", "Hot", "Warm", "Cold"])
    sel_gran = f6.selectbox("Trend", ["weekly", "daily"])

try:
    data = fetch_overview_cached(
        start_date=start_dt.isoformat(),
        end_date=end_dt.isoformat(),
        source=sel_source,
        campaign_id=sel_camp_id,
        score_tier=sel_tier,
        granularity=sel_gran,
    )
except APIError as exc:
    st.error(str(exc))
    st.stop()

kpis = data["kpis"]
comp_label = data["filters"]["comparison_label"]
st.caption(f"Period comparison deltas shown **{comp_label}**.")

# --- 1. Top KPI Cards with Change vs Previous Period ---
k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric(
    "Total Leads",
    f"{kpis['total_leads']:,}",
    delta=f"{kpis['total_leads_delta']:+d} ({kpis['total_leads_delta_pct']:+.1f}%)",
)
k2.metric(
    "🔥 Hot Leads",
    f"{kpis['hot_leads']:,}",
    delta=f"{kpis['hot_leads_delta']:+d} ({kpis['hot_leads_delta_pct']:+.1f}%)",
)
k3.metric(
    "Conversion Rate",
    f"{kpis['conversion_rate_pct']:.1f}%",
    delta=f"{kpis['conversion_rate_delta_pp']:+.1f} pp",
)
k4.metric(
    "Avg Response Time",
    f"{kpis['avg_response_time_hours']:.1f} hrs",
    delta=f"{kpis['avg_response_time_delta_hrs']:+.1f} hrs",
    delta_color="inverse",
)
k5.metric(
    "Follow-ups Sent",
    f"{kpis['followups_sent']:,}",
    delta=f"{kpis['followups_sent_delta']:+d}",
)
k6.metric(
    "Est. Revenue Pipeline",
    format_inr(kpis["estimated_revenue_pipeline_inr"]),
    delta=f"{kpis['pipeline_delta_pct']:+.1f}%",
)

st.divider()

# --- 2. Six Interactive Plotly Charts ---
# Row 1: Conversion Funnel & Leads/Conversions by Source
r1_l, r1_r = st.columns([1.0, 1.3])

with r1_l:
    st.subheader("🔻 Conversion Funnel")
    funnel_df = pd.DataFrame(data["conversion_funnel"])
    fig_funnel = px.funnel(
        funnel_df,
        x="count",
        y="stage",
        color="stage",
        color_discrete_sequence=["#0ea5e9", "#6366f1", "#f59e0b", "#10b981"],
    )
    fig_funnel.update_layout(height=360, showlegend=False, margin=dict(l=10, r=20, t=20, b=10))
    st.plotly_chart(fig_funnel, width="stretch")

with r1_r:
    st.subheader("📢 Leads & Conversions by Source")
    src_df = pd.DataFrame(data["by_source"])
    if not src_df.empty:
        fig_src = go.Figure()
        fig_src.add_bar(name="Total Leads", x=src_df["source"], y=src_df["leads"], marker_color="#3b82f6")
        fig_src.add_bar(name="Won Deals", x=src_df["source"], y=src_df["won"], marker_color="#10b981")
        fig_src.add_trace(
            go.Scatter(
                name="Conversion Rate (%)",
                x=src_df["source"],
                y=src_df["conversion_rate_pct"],
                yaxis="y2",
                mode="lines+markers+text",
                text=[f"{v:.0f}%" for v in src_df["conversion_rate_pct"]],
                textposition="top center",
                line=dict(color="#f59e0b", width=2.5),
            )
        )
        fig_src.update_layout(
            barmode="group",
            height=360,
            yaxis=dict(title="Leads"),
            yaxis2=dict(title="Conv Rate (%)", overlaying="y", side="right", range=[0, 100]),
            legend=dict(orientation="h", y=1.12),
            margin=dict(l=10, r=10, t=35, b=20),
        )
        st.plotly_chart(fig_src, width="stretch")
    else:
        st.info("No source data for current filters.")

# Row 2: Score Distribution & Leads Over Time
r2_l, r2_r = st.columns([1.0, 1.3])

with r2_l:
    st.subheader("🎯 Lead Score Distribution (Hot / Warm / Cold)")
    tier_df = pd.DataFrame(data["score_distribution"]["tiers"])
    fig_tier = px.pie(
        tier_df,
        names="tier",
        values="count",
        hole=0.48,
        color="key",
        color_discrete_map={"Hot": "#ef4444", "Warm": "#f59e0b", "Cold": "#3b82f6"},
    )
    fig_tier.update_traces(textinfo="percent+label+value")
    fig_tier.update_layout(height=350, showlegend=False, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig_tier, width="stretch")

with r2_r:
    st.subheader(f"📈 Leads Over Time ({sel_gran.title()})")
    trend_df = pd.DataFrame(data["leads_over_time"])
    if not trend_df.empty:
        fig_trend = go.Figure()
        fig_trend.add_trace(
            go.Scatter(
                x=trend_df["period"],
                y=trend_df["total_leads"],
                mode="lines+markers",
                name="Total Leads",
                line=dict(color="#2563eb", width=2.5),
                fill="tozeroy",
                fillcolor="rgba(37, 99, 235, 0.08)",
            )
        )
        fig_trend.add_trace(
            go.Scatter(
                x=trend_df["period"],
                y=trend_df["hot_leads"],
                mode="lines+markers",
                name="Hot Leads",
                line=dict(color="#ef4444", width=2),
            )
        )
        fig_trend.add_trace(
            go.Scatter(
                x=trend_df["period"],
                y=trend_df["won_leads"],
                mode="lines+markers",
                name="Won Deals",
                line=dict(color="#10b981", width=2),
            )
        )
        fig_trend.update_layout(
            height=350,
            xaxis_title="Period",
            yaxis_title="Leads",
            legend=dict(orientation="h", y=1.12),
            margin=dict(l=10, r=10, t=35, b=20),
        )
        st.plotly_chart(fig_trend, width="stretch")
    else:
        st.info("No lead timeline data for current filters.")

# Row 3: Campaign Performance & Follow-up Performance
r3_l, r3_r = st.columns([1.3, 1.0])

with r3_l:
    st.subheader("📣 Campaign Performance (Leads & Conversions)")
    camp_df = pd.DataFrame(data["campaign_performance"])
    if not camp_df.empty:
        camp_df["short_name"] = camp_df["name"].apply(lambda s: s[:28] + ("..." if len(s) > 28 else ""))
        fig_camp = go.Figure()
        fig_camp.add_bar(name="Leads Generated", x=camp_df["short_name"], y=camp_df["leads_generated"], marker_color="#6366f1")
        fig_camp.add_bar(name="Won Conversions", x=camp_df["short_name"], y=camp_df["won_leads"], marker_color="#10b981")
        fig_camp.update_layout(
            barmode="group",
            height=350,
            yaxis_title="Count",
            legend=dict(orientation="h", y=1.12),
            margin=dict(l=10, r=10, t=35, b=40),
        )
        st.plotly_chart(fig_camp, width="stretch")
    else:
        st.info("No campaign performance rows match the current filter.")

with r3_r:
    st.subheader("💬 Follow-up Performance (Sent vs Replied)")
    fu = data["followup_performance"]
    fu_ch = pd.DataFrame(fu["by_channel"])
    if not fu_ch.empty:
        fig_fu = go.Figure()
        fig_fu.add_bar(name="Sent", x=fu_ch["channel"], y=fu_ch["sent"], marker_color="#0ea5e9")
        fig_fu.add_bar(name="Replied", x=fu_ch["channel"], y=fu_ch["replied"], marker_color="#10b981")
        fig_fu.update_layout(
            barmode="group",
            height=300,
            yaxis_title="Messages",
            legend=dict(orientation="h", y=1.14),
            margin=dict(l=10, r=10, t=35, b=10),
        )
        st.plotly_chart(fig_fu, width="stretch")
    else:
        st.info("No sent follow-ups in the filtered selection yet.")
    st.caption(
        f"Overall Reply Rate: **{fu['reply_rate_pct']}%** ({fu['replied']}/{fu['sent']} sent)  •  "
        f"Pending Approval: **{fu['pending']}**  •  Skipped: **{fu['skipped']}**"
    )

st.divider()

# --- 3. AI Insights Box (Aggregated Metrics Only — No PII) ---
st.subheader("🧠 AI Growth Insights & Recommended Actions")

if "insights_nonce" not in st.session_state:
    st.session_state["insights_nonce"] = 0

iq1, iq2 = st.columns([3.0, 1.1])
custom_q = iq1.text_input(
    "Optional focus question for AI analyst",
    placeholder="e.g., Where should we shift our ad budget next month to maximize Won deals?",
    key="ai_insights_custom_q",
)
if iq2.button("🔄 Refresh insights", type="primary", width="stretch"):
    st.session_state["insights_nonce"] += 1
    fetch_insights_cached.clear()

with st.spinner("Analyzing aggregated performance metrics..."):
    try:
        insights_data = fetch_insights_cached(
            start_date=start_dt.isoformat(),
            end_date=end_dt.isoformat(),
            source=sel_source,
            campaign_id=sel_camp_id,
            score_tier=sel_tier,
            custom_question=custom_q.strip(),
            nonce=st.session_state["insights_nonce"],
        )
    except APIError as exc:
        st.error(str(exc))
        insights_data = None

if insights_data:
    st.success(f"**Executive Summary:** {insights_data['executive_summary']}")
    st.caption(
        f"🔒 {insights_data['privacy_note']}  •  Engine: `{insights_data['generation_mode']}`"
    )
    ins_items = insights_data.get("insights", [])
    i_cols = st.columns(2)
    for idx, item in enumerate(ins_items):
        with i_cols[idx % 2]:
            with st.container(border=True):
                st.markdown(f"**{idx + 1}. {item['title']}**  `{item['impact_area']}`")
                st.write(f"**Finding:** {item['finding']}")
                st.info(f"**Recommended Action:** {item['recommended_action']}")

st.divider()

# --- 4. "Before vs After" Demo Impact Panel ---
bva = data["before_vs_after"]
st.subheader("⚡ Before vs After AI Business Growth Platform (Demo / Estimated Benchmark)")
st.warning(f"ℹ️ **{bva['disclaimer']}**")

bva_l, bva_r = st.columns([1.2, 1.4])
with bva_l:
    bef = bva["before"]
    aft = bva["after"]
    speedup = round(bef["avg_response_time_hours"] / max(aft["avg_response_time_hours"], 0.1), 1)
    conv_lift = round(aft["conversion_rate_pct"] / max(bef["conversion_rate_pct"], 0.1), 1)

    bm1, bm2 = st.columns(2)
    bm1.metric(
        "Response Time (Before → After)",
        f"{aft['avg_response_time_hours']:.1f} hrs",
        delta=f"-{bef['avg_response_time_hours'] - aft['avg_response_time_hours']:.1f} hrs ({speedup}x faster)",
        delta_color="normal",
    )
    bm2.metric(
        "Conversion Rate (Before → After)",
        f"{aft['conversion_rate_pct']:.1f}%",
        delta=f"+{aft['conversion_rate_pct'] - bef['conversion_rate_pct']:.1f} pp ({conv_lift}x lift)",
    )
    st.metric(
        "Follow-up Consistency (Before → After)",
        f"{aft['followup_consistency_pct']:.0f}%",
        delta=f"+{aft['followup_consistency_pct'] - bef['followup_consistency_pct']:.0f} pp (automated sequences)",
    )

with bva_r:
    bva_df = pd.DataFrame(
        [
            {"Metric": "Avg Response Time (hrs, lower=better)", "Stage": "Before (Manual Est.)", "Value": bva["before"]["avg_response_time_hours"]},
            {"Metric": "Avg Response Time (hrs, lower=better)", "Stage": "After (AI Business Growth Platform)", "Value": bva["after"]["avg_response_time_hours"]},
            {"Metric": "Lead Conversion Rate (%)", "Stage": "Before (Manual Est.)", "Value": bva["before"]["conversion_rate_pct"]},
            {"Metric": "Lead Conversion Rate (%)", "Stage": "After (AI Business Growth Platform)", "Value": bva["after"]["conversion_rate_pct"]},
        ]
    )
    fig_bva = px.bar(
        bva_df,
        x="Metric",
        y="Value",
        color="Stage",
        barmode="group",
        text="Value",
        color_discrete_map={"Before (Manual Est.)": "#94a3b8", "After (AI Business Growth Platform)": "#10b981"},
        title="Demo Benchmark: Manual Process vs AI-Powered Automation",
    )
    fig_bva.update_traces(texttemplate="%{text:.1f}", textposition="outside")
    fig_bva.update_layout(height=310, margin=dict(l=10, r=10, t=40, b=20))
    st.plotly_chart(fig_bva, width="stretch")

st.divider()

# --- 5. Export Reports (CSV & PDF Summary) ---
st.subheader("📥 Export Executive Report")
ex1, ex2 = st.columns(2)

with ex1:
    try:
        csv_bytes = api.download_analytics_file(
            fmt="csv",
            start_date=start_dt.isoformat(),
            end_date=end_dt.isoformat(),
            source=sel_source,
            campaign_id=sel_camp_id,
            score_tier=sel_tier,
        )
        st.download_button(
            "⬇️ Download Analytics Report (CSV)",
            data=csv_bytes,
            file_name="ai_business_growth_platform_report.csv",
            mime="text/csv",
            width="stretch",
        )
    except APIError as exc:
        st.error(str(exc))

with ex2:
    try:
        pdf_bytes = api.download_analytics_file(
            fmt="pdf",
            start_date=start_dt.isoformat(),
            end_date=end_dt.isoformat(),
            source=sel_source,
            campaign_id=sel_camp_id,
            score_tier=sel_tier,
        )
        st.download_button(
            "⬇️ Download Executive Summary (PDF)",
            data=pdf_bytes,
            file_name="ai_business_growth_platform_summary.pdf",
            mime="application/pdf",
            type="primary",
            width="stretch",
        )
    except APIError as exc:
        st.error(str(exc))
