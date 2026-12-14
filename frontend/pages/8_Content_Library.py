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
    page_title="Marketing Library | AI Business Growth Platform",
    page_icon="📚",
    layout="wide",
)
if render_brand_sidebar() is None:
    st.stop()


def format_inr(amount: float) -> str:
    if amount >= 1_00_00_000:
        return f"₹{amount / 1_00_00_000:.2f} Cr"
    if amount >= 1_00_000:
        return f"₹{amount / 1_00_000:.1f} L"
    return f"₹{amount:,.0f}"


st.title("📚 Saved Content, Social & Campaign Library")
st.caption("Browse, search, inspect, and manage every AI-generated marketing asset persisted in SQLite.")

try:
    content_items = api.list_content_library()
    social_posts = api.list_social_posts()
    campaigns = api.list_campaigns()
    rag_status = api.list_rag_documents()
except APIError as exc:
    st.error(f"Backend unreachable: {exc}")
    st.stop()

k1, k2, k3, k4 = st.columns(4)
k1.metric("✍️ Saved Content Assets", len(content_items))
k2.metric("📅 Social Calendar Posts", len(social_posts))
k3.metric("📣 Saved Campaigns", len(campaigns))
k4.metric("📎 RAG Knowledge Docs", rag_status["documents_count"])

tab_content, tab_social, tab_campaigns = st.tabs(
    [
        f"✍️ Content Assets ({len(content_items)})",
        f"📅 Social Plans ({len(social_posts)} posts)",
        f"📣 Marketing Campaigns ({len(campaigns)})",
    ]
)

# --- Tab 1: Content Library ---
with tab_content:
    f1, f2, f3 = st.columns([2.0, 1.0, 1.0])
    search_c = f1.text_input("Search content by topic or keyword", key="lib_search_content")
    type_f = f2.selectbox(
        "Content Type",
        ["All", "Blog Post", "Email Newsletter", "Landing Page Copy", "Ad Copy"],
        key="lib_type_f",
    )
    lang_f = f3.selectbox("Language", ["All", "English", "Hindi", "Hinglish"], key="lib_lang_f")

    filtered_c = [
        item
        for item in content_items
        if (type_f == "All" or item["content_type"] == type_f)
        and (lang_f == "All" or item["language"] == lang_f)
        and (
            not search_c.strip()
            or search_c.lower() in item["topic"].lower()
            or search_c.lower() in item["draft"].lower()
        )
    ]

    if not filtered_c:
        st.info("No saved content items match this filter.")
    else:
        for item in filtered_c:
            ts = item["created_at"][:16].replace("T", " ")
            with st.expander(
                f"#{item['id']} • {item['topic']}  [{item['content_type']} | {item['language']} | {ts}]"
            ):
                st.caption(
                    f"Tone: **{item['tone']}**  •  Meta Title: **{item.get('meta_title') or '—'}**  •  "
                    f"Keywords: {', '.join(item.get('seo_keywords') or [])}"
                )
                if item.get("rag_sources"):
                    st.caption(f"📚 RAG Sources: {', '.join(item['rag_sources'])}")
                st.markdown(item["draft"])
                rewrites = item.get("channel_rewrites") or {}
                if rewrites:
                    rw1, rw2, rw3 = st.columns(3)
                    rw1.markdown(f"**LinkedIn:**\n\n{rewrites.get('linkedin', '—')}")
                    rw2.markdown(f"**Instagram:**\n\n{rewrites.get('instagram', '—')}")
                    rw3.markdown(f"**WhatsApp:**\n\n{rewrites.get('whatsapp', '—')}")
                if st.button("🗑️ Delete Asset", key=f"del_content_{item['id']}"):
                    api.delete_content_item(item["id"])
                    st.rerun()

# --- Tab 2: Social Plans ---
with tab_social:
    if not social_posts:
        st.info("No social posts saved yet.")
    else:
        plans = sorted({p["plan_name"] for p in social_posts})
        sel_p = st.selectbox("Filter by Social Plan", ["All"] + plans, key="lib_social_plan")
        filtered_s = [p for p in social_posts if sel_p == "All" or p["plan_name"] == sel_p]
        s_df = pd.DataFrame(
            [
                {
                    "ID": p["id"],
                    "Plan": p["plan_name"],
                    "Day": p["day_number"],
                    "Date": p["scheduled_date"],
                    "Platform": p["platform"],
                    "Status": p["status"],
                    "Post Idea": p.get("post_idea") or p["content_pillar"],
                    "Caption": p["caption"],
                    "Best Time": p["best_posting_time"],
                    "Image Prompt": p.get("image_prompt") or "",
                }
                for p in filtered_s
            ]
        )
        st.dataframe(s_df, width="stretch", hide_index=True, height=420)
        st.download_button(
            "⬇️ Download Filtered Social Posts CSV",
            data=s_df.to_csv(index=False).encode("utf-8"),
            file_name="library_social_posts.csv",
            mime="text/csv",
        )

# --- Tab 3: Saved Campaigns ---
with tab_campaigns:
    if not campaigns:
        st.info("No marketing campaigns saved yet.")
    else:
        for camp in campaigns:
            ts = camp["created_at"][:16].replace("T", " ")
            with st.expander(
                f"#{camp['id']} • {camp['name']}  [{format_inr(camp['budget'])} | {camp['duration']} | {camp['status']} | {ts}]"
            ):
                st.write(f"**Product:** {camp['product']}  |  **Goal:** {camp['goal']}")
                st.write(f"**Core Messaging:** {camp['core_messaging']}")
                channels = camp.get("recommended_channels") or []
                if channels:
                    st.markdown(
                        "**Channel Split:** "
                        + " | ".join(f"{c['channel']} ({c.get('budget_share_pct', 0)}%)" for c in channels)
                    )
                c1, c2 = st.columns([1.5, 1.0])
                if c1.button("💬 Create Follow-ups for Leads", key=f"lib_camp_fu_{camp['id']}"):
                    res = api.create_campaign_followups(camp["id"], max_leads=3)
                    st.success(res["message"])
                if c2.button("🗑️ Delete Campaign", key=f"del_camp_{camp['id']}"):
                    api.delete_campaign(camp["id"])
                    st.rerun()
