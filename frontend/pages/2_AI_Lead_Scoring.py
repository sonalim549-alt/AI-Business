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
    page_title="AI Lead Scoring | AI Business Growth Platform",
    page_icon="🎯",
    layout="wide",
)
if render_brand_sidebar() is None:
    st.stop()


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


st.title("🎯 AI Lead Scoring & Call-Today Priority Engine")
st.caption(
    "Hybrid scoring combining configurable business rules (0–100) + scikit-learn Random Forest "
    "conversion probability with per-lead explainability and zero stage leakage."
)

# Load model info + all leads summary
try:
    model_info = api.get_model_info()
    all_leads_res = api.list_leads(limit=500)
    all_leads = all_leads_res["items"]
except APIError as exc:
    st.error(f"Could not load scoring data from backend: {exc}")
    st.stop()

metrics = model_info.get("metrics")
cfg = model_info.get("scoring_config", {})

hot_cnt = sum(1 for l in all_leads if l["score_tier"] == "Hot")
warm_cnt = sum(1 for l in all_leads if l["score_tier"] == "Warm")
cold_cnt = sum(1 for l in all_leads if l["score_tier"] == "Cold")
avg_score = round(sum(l["final_score"] for l in all_leads) / max(len(all_leads), 1), 1)

# Top KPI Bar
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("🔥 Hot Leads (70+)", hot_cnt)
k2.metric("🌤️ Warm Leads (40–69)", warm_cnt)
k3.metric("❄️ Cold Leads (<40)", cold_cnt)
k4.metric("Avg Lead Score", f"{avg_score}/100")
k5.metric(
    "RF Model ROC-AUC",
    f"{metrics['roc_auc']:.3f}" if metrics else "Not Trained",
    delta=f"Acc {metrics['accuracy']*100:.1f}%" if metrics else None,
)

# Global Action Buttons
act_col1, act_col2, act_col3 = st.columns([1.2, 1.2, 2.6])
if act_col1.button("🔄 Retrain Random Forest Model", type="primary", width="stretch"):
    with st.spinner("Training Random Forest on current database leads & rescoring all..."):
        try:
            res = api.retrain_scoring_model(rescore_after=True)
            m = res["metrics"]
            st.success(
                f"Model retrained! Accuracy: {m['accuracy']*100:.1f}% | "
                f"Precision: {m['precision']*100:.1f}% | Recall: {m['recall']*100:.1f}% | "
                f"ROC-AUC: {m['roc_auc']:.3f}"
            )
            st.rerun()
        except APIError as exc:
            st.error(str(exc))

if act_col2.button("⚡ Rescore All Leads", width="stretch"):
    with st.spinner("Rescoring all leads..."):
        try:
            res = api.score_all_leads()
            st.success(
                f"Rescored {res['total_rescored']} leads "
                f"(Hot: {res['tier_counts']['Hot']}, Warm: {res['tier_counts']['Warm']}, Cold: {res['tier_counts']['Cold']})."
            )
            st.rerun()
        except APIError as exc:
            st.error(str(exc))

blend = cfg.get("blend_weights", {"rules": 0.45, "ml": 0.55})
act_col3.info(
    f"**Active Blend:** {int(blend['rules']*100)}% Rules Score + {int(blend['ml']*100)}% Random Forest Probability  |  "
    f"**Tiers:** Hot ≥ {cfg.get('tier_thresholds', {}).get('hot', 70)}, "
    f"Warm {cfg.get('tier_thresholds', {}).get('warm', 40)}–69, Cold < 40"
)

tab_call, tab_model, tab_explain = st.tabs(
    [
        "📞 Call Today Priority List",
        "🤖 ML Model & Feature Importance",
        "🔍 Lead Score Breakdown & Rules Config",
    ]
)

# --- Tab 1: Call Today Priority List ---
with tab_call:
    st.subheader("📞 Call Today — Highest-Priority Open Leads")
    st.caption("Automatically filters out Won/Lost leads and ranks active leads by blended AI score.")

    cf1, cf2, cf3 = st.columns([1.2, 1.2, 1.0])
    v_filter = cf1.selectbox("Business Vertical", ["All", "Real Estate", "Coaching Institute"])
    min_s = cf2.slider("Minimum Score", 0, 100, 40)
    top_n = cf3.number_input("Show Top N Leads", min_value=5, max_value=100, value=20, step=5)

    try:
        call_leads = api.get_call_today_leads(
            limit=int(top_n),
            min_score=int(min_s),
            business_vertical=v_filter,
        )
    except APIError as exc:
        st.error(str(exc))
        call_leads = []

    if not call_leads:
        st.info("No open leads match the selected score/vertical threshold.")
    else:
        for rank, lead in enumerate(call_leads, start=1):
            with st.container(border=True):
                c_left, c_mid, c_right = st.columns([2.2, 2.2, 1.1])
                with c_left:
                    st.markdown(
                        f"**#{rank} • {lead['name']}** (`Lead #{lead['id']}`) — "
                        f"**{tier_badge(lead['score_tier'], lead['final_score'])}**"
                    )
                    st.caption(
                        f"{lead['business_vertical']} • {lead.get('city') or '—'} • "
                        f"Stage: **{lead['stage']}** • Budget: **{format_inr(lead['budget'])}** • "
                        f"Source: **{lead['source']}**"
                    )
                    st.write(f"📞 **{lead.get('phone') or 'No phone'}**  |  Need: {lead.get('need') or '—'}")
                with c_mid:
                    st.markdown(f"**Why call:** {lead.get('score_reason') or '—'}")
                    resp_str = (
                        f"{lead['response_time_hours']:.1f}h"
                        if lead.get("response_time_hours") is not None
                        else "No reply"
                    )
                    st.caption(
                        f"Rules: **{lead['rules_score']}** | ML: **{lead['ml_score']}** | "
                        f"Opens: {lead.get('email_opens', 0)} | Visits: {lead.get('site_visits', 0)} | "
                        f"Replies: {lead.get('replies_count', 0)} | Reply Speed: {resp_str}"
                    )
                with c_right:
                    if st.button("📞 Log Call", key=f"call_btn_{lead['id']}", width="stretch"):
                        try:
                            api.add_lead_activity(
                                lead["id"],
                                "call",
                                f"Priority outbound call placed (AI Score: {lead['final_score']} - {lead['score_tier']}).",
                            )
                            if lead["stage"] == "New":
                                api.update_lead_stage(lead["id"], "Contacted", "Moved after Call Today outreach")
                            st.success(f"Logged call for {lead['name']}!")
                            st.rerun()
                        except APIError as exc:
                            st.error(str(exc))

# --- Tab 2: ML Model & Feature Importance ---
with tab_model:
    st.subheader("🤖 Random Forest Classifier Performance")

    if not metrics:
        st.warning("No trained model found yet. Click **🔄 Retrain Random Forest Model** above to train on your seed data.")
    else:
        st.success(f"✅ Leakage Guard Active: {metrics['leakage_guard']}")
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Test Accuracy", f"{metrics['accuracy'] * 100:.1f}%")
        m2.metric("5-Fold CV Accuracy", f"{metrics.get('cv_accuracy', metrics['accuracy']) * 100:.1f}%")
        m3.metric("Precision", f"{metrics['precision'] * 100:.1f}%")
        m4.metric("Recall", f"{metrics['recall'] * 100:.1f}%")
        m5.metric("ROC-AUC", f"{metrics['roc_auc']:.3f}")

        st.caption(
            f"Model: `{metrics['model_type']}`  •  Target: `{metrics['target_label']}`  •  "
            f"Train/Test Split: **{metrics['train_size']} / {metrics['test_size']}** "
            f"(Total: {metrics['dataset_size']}, Won: {metrics['won_count']} [{metrics['conversion_rate']*100:.1f}%])  •  "
            f"Trained at: `{metrics['trained_at'][:19].replace('T', ' ')} UTC`"
        )

        # Feature Importance Bar Chart
        imp_df = pd.DataFrame(metrics["feature_importances"])
        if not imp_df.empty:
            imp_df["Importance (%)"] = (imp_df["importance"] * 100).round(2)
            fig = px.bar(
                imp_df.sort_values("Importance (%)", ascending=True),
                x="Importance (%)",
                y="label",
                orientation="h",
                title="Random Forest Feature Importance (Zero-Leakage Pre-Conversion Features)",
                labels={"label": "Feature", "Importance (%)": "Importance (%)"},
                text="Importance (%)",
                color="Importance (%)",
                color_continuous_scale="Tealgrn",
            )
            fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
            fig.update_layout(height=420, coloraxis_showscale=False, margin=dict(l=10, r=40, t=50, b=20))
            st.plotly_chart(fig, width="stretch")

        # Score Distribution Comparison
        if all_leads:
            df_scores = pd.DataFrame(all_leads)
            fig_hist = px.histogram(
                df_scores,
                x="final_score",
                color="score_tier",
                nbins=20,
                title="Final Blended Lead Score Distribution Across All Leads",
                labels={"final_score": "Final Score (0–100)", "score_tier": "Tier"},
                color_discrete_map={"Hot": "#ef4444", "Warm": "#f59e0b", "Cold": "#3b82f6"},
            )
            fig_hist.update_layout(height=340, margin=dict(l=10, r=20, t=50, b=20))
            st.plotly_chart(fig_hist, width="stretch")

# --- Tab 3: Single-Lead Breakdown & Config ---
with tab_explain:
    left_col, right_col = st.columns([1.4, 1.0])

    with left_col:
        st.subheader("🔍 Inspect & Score Any Single Lead")
        if all_leads:
            lead_map = {
                l["id"]: f"#{l['id']} — {l['name']} ({tier_badge(l['score_tier'], l['final_score'])})"
                for l in all_leads
            }
            chosen_id = st.selectbox(
                "Choose a lead",
                options=list(lead_map.keys()),
                format_func=lambda lid: lead_map[lid],
            )
            if st.button("⚡ Score Selected Lead Now", type="primary"):
                try:
                    breakdown = api.score_lead(chosen_id)
                    st.session_state["last_score_breakdown"] = breakdown
                except APIError as exc:
                    st.error(str(exc))

            breakdown = st.session_state.get("last_score_breakdown")
            if breakdown and breakdown.get("lead_id") == chosen_id:
                b1, b2, b3 = st.columns(3)
                b1.metric("Rules Score", f"{breakdown['rules_score']}/100")
                b2.metric("ML Score", f"{breakdown['ml_score']}/100")
                b3.metric("Final Score", tier_badge(breakdown["score_tier"], breakdown["final_score"]))
                st.success(f"**One-line Reason:** {breakdown['score_reason']}")

                comp_df = pd.DataFrame(
                    [
                        {"Factor": k.replace("_", " ").title(), "Points Earned": v, "Max Weight": cfg["rules_weights"].get(k, 0)}
                        for k, v in breakdown["rules_breakdown"].items()
                    ]
                )
                st.dataframe(comp_df, width="stretch", hide_index=True)

    with right_col:
        st.subheader("⚙️ Active Rules Weights Config")
        st.caption("Loaded from `backend/scoring_config.json`")
        rw = cfg.get("rules_weights", {})
        rw_df = pd.DataFrame(
            [{"Component": k.replace("_", " ").title(), "Max Points": v} for k, v in rw.items()]
        )
        st.dataframe(rw_df, width="stretch", hide_index=True)

        sq = cfg.get("source_quality_scores", {})
        sq_df = pd.DataFrame(
            sorted(
                [{"Source": k, "Quality Weight": v} for k, v in sq.items()],
                key=lambda x: x["Quality Weight"],
                reverse=True,
            )
        )
        st.markdown("**Source Quality Multipliers**")
        st.dataframe(sq_df, width="stretch", hide_index=True)
