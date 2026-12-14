import sys
from datetime import date
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd
import streamlit as st

from frontend.api_client import APIError, api
from frontend.ui_theme import render_brand_sidebar

st.set_page_config(
    page_title="Social Media Planner | AI Business Growth Platform",
    page_icon="📅",
    layout="wide",
)
if render_brand_sidebar() is None:
    st.stop()

ALL_PLATFORMS = ["Instagram", "LinkedIn", "Facebook", "WhatsApp", "X"]
FREQUENCIES = ["Daily (30 posts)", "5x / week (22 posts)", "3x / week (15 posts)"]

st.title("📅 30-Day Social Media Content Planner")
st.caption(
    "Generate a full 30-day Indian SMB calendar with captions, hashtags, optimal IST posting times, "
    "and AI image prompts — edit any post, mark Planned/Posted, and export to CSV."
)

try:
    profile = api.get_business_profile()
    plan_names = api.list_social_plans()
except APIError as exc:
    st.error(f"Backend unreachable: {exc}")
    st.stop()

st.info(
    f"**Active Brand Context:** {profile['business_name']} ({profile['industry']}, {profile['city']})"
)

# Generator Expander
with st.expander("✨ Generate New 30-Day Social Media Calendar", expanded=len(plan_names) == 0):
    with st.form("social_plan_form"):
        f1, f2, f3 = st.columns([1.4, 1.2, 1.0])
        plan_name_in = f1.text_input("Plan Name (optional)", placeholder="e.g., Jan 2027 Festive Lead Drive")
        month_in = f2.text_input("Month *", value="January 2027")
        start_dt = f3.date_input("Start Date", value=date.today())

        f4, f5 = st.columns([1.5, 1.2])
        platforms_in = f4.multiselect("Platforms *", ALL_PLATFORMS, default=["Instagram", "LinkedIn", "Facebook", "WhatsApp"])
        freq_in = f5.selectbox("Posting Frequency", FREQUENCIES)

        goal_in = st.text_input(
            "Campaign / Content Goal *",
            value="Lead Generation, Weekend Site Visits / Demo Bookings & Local Trust",
        )
        festivals_in = st.text_input(
            "Festivals & Local Events",
            value="New Year, Makar Sankranti, Republic Day, Weekend Open House / Scholarship Test",
        )

        if st.form_submit_button("✨ Generate 30-Day Calendar", type="primary", width="stretch"):
            if not platforms_in:
                st.warning("Select at least one platform.")
            else:
                with st.spinner("Generating 30-day calendar with captions, hashtags, times & image prompts..."):
                    try:
                        res = api.generate_social_plan(
                            {
                                "plan_name": plan_name_in.strip() or None,
                                "platforms": platforms_in,
                                "posting_frequency": freq_in,
                                "goal": goal_in.strip(),
                                "month": month_in.strip(),
                                "start_date": start_dt.isoformat(),
                                "festivals_events": festivals_in.strip(),
                            }
                        )
                        st.session_state["active_social_plan"] = res["plan_name"]
                        st.success(
                            f"Generated '{res['plan_name']}' ({res['count']} posts, mode: `{res['generation_mode']}`)!"
                        )
                        st.rerun()
                    except APIError as exc:
                        st.error(str(exc))

st.divider()

# Filters, View Toggle & CSV Export
plan_names = api.list_social_plans()
default_plan = st.session_state.get("active_social_plan")
plan_opts = ["All"] + plan_names
plan_idx = plan_opts.index(default_plan) if default_plan in plan_opts else (1 if plan_names else 0)

c1, c2, c3, c4 = st.columns([1.8, 1.0, 1.0, 1.2])
sel_plan = c1.selectbox("Select Plan", plan_opts, index=plan_idx)
sel_platform = c2.selectbox("Platform", ["All"] + ALL_PLATFORMS)
sel_status = c3.selectbox("Status", ["All", "Planned", "Posted"])
view_mode = c4.radio("View", ["Calendar View", "Table View"], horizontal=True)

try:
    posts = api.list_social_posts(plan_name=sel_plan, platform=sel_platform, status=sel_status)
except APIError as exc:
    st.error(str(exc))
    posts = []

if not posts:
    st.info("No social posts found for the selected filter. Generate a 30-day calendar above!")
    st.stop()

planned_cnt = sum(1 for p in posts if p["status"] == "Planned")
posted_cnt = sum(1 for p in posts if p["status"] == "Posted")

m1, m2, m3, m4 = st.columns([1, 1, 1, 1.4])
m1.metric("Total Posts", len(posts))
m2.metric("Planned", planned_cnt)
m3.metric("Posted", posted_cnt)

# CSV Export
export_df = pd.DataFrame(
    [
        {
            "Plan": p["plan_name"],
            "Day": p["day_number"],
            "Date": p["scheduled_date"],
            "Platform": p["platform"],
            "Pillar": p["content_pillar"],
            "Post Idea": p.get("post_idea") or "",
            "Caption": p["caption"],
            "Hashtags": " ".join(p.get("hashtags") or []),
            "Suggested Time": p["best_posting_time"],
            "Image Prompt": p.get("image_prompt") or "",
            "Status": p["status"],
        }
        for p in posts
    ]
)
m4.download_button(
    "⬇️ Export Calendar to CSV",
    data=export_df.to_csv(index=False).encode("utf-8"),
    file_name="social_media_30day_calendar.csv",
    mime="text/csv",
    width="stretch",
)

if view_mode == "Table View":
    st.dataframe(export_df, width="stretch", hide_index=True, height=440)
else:
    # Weekly Calendar Grid (Week 1 to Week 5)
    for week_idx in range(5):
        start_d = week_idx * 7 + 1
        end_d = min(30, (week_idx + 1) * 7)
        week_posts = [p for p in posts if start_d <= p["day_number"] <= end_d]
        if not week_posts:
            continue
        st.markdown(f"### 📆 Week {week_idx + 1} (Days {start_d}–{end_d})")
        cols = st.columns(min(3, len(week_posts)))
        for idx, p in enumerate(week_posts):
            with cols[idx % len(cols)]:
                with st.container(border=True):
                    badge = "✅ Posted" if p["status"] == "Posted" else "🗓️ Planned"
                    st.markdown(f"**Day {p['day_number']} ({p['scheduled_date']})** • `{p['platform']}` • {badge}")
                    st.caption(f"{p['content_pillar']} • Best time: **{p['best_posting_time']}**")
                    if p.get("post_idea"):
                        st.markdown(f"**Idea:** {p['post_idea']}")
                    st.write(p["caption"][:160] + ("..." if len(p["caption"]) > 160 else ""))
                    st.caption(" ".join(p.get("hashtags") or []))

                    next_status = "Posted" if p["status"] != "Posted" else "Planned"
                    btn_lbl = "Mark Posted ✅" if next_status == "Posted" else "Mark Planned"
                    if st.button(btn_lbl, key=f"tog_post_{p['id']}", width="stretch"):
                        try:
                            api.update_social_post(p["id"], {"status": next_status})
                            st.rerun()
                        except APIError as exc:
                            st.error(str(exc))

# Inline Post Editor
st.divider()
st.subheader("✏️ Edit Any Post & Image Prompt")
post_map = {
    p["id"]: f"Day {p['day_number']} ({p['scheduled_date']}) — {p['platform']} | {p.get('post_idea') or p['content_pillar']} [{p['status']}]"
    for p in posts
}
sel_post_id = st.selectbox(
    "Choose a post to edit",
    options=list(post_map.keys()),
    format_func=lambda pid: post_map[pid],
)
post_obj = next(p for p in posts if p["id"] == sel_post_id)

with st.form(f"edit_social_{post_obj['id']}"):
    ec1, ec2, ec3 = st.columns(3)
    e_plat = ec1.selectbox(
        "Platform",
        ALL_PLATFORMS,
        index=ALL_PLATFORMS.index(post_obj["platform"]) if post_obj["platform"] in ALL_PLATFORMS else 0,
    )
    e_time = ec2.text_input("Suggested Time", value=post_obj["best_posting_time"])
    e_status = ec3.selectbox(
        "Status",
        ["Planned", "Posted"],
        index=0 if post_obj["status"] != "Posted" else 1,
    )
    e_idea = st.text_input("Post Idea", value=post_obj.get("post_idea") or "")
    e_caption = st.text_area("Caption", value=post_obj["caption"], height=100)
    e_tags = st.text_input("Hashtags (space-separated)", value=" ".join(post_obj.get("hashtags") or []))
    e_img = st.text_area("AI Image Prompt", value=post_obj.get("image_prompt") or "", height=70)

    if st.form_submit_button("💾 Save Post Changes", type="primary", width="stretch"):
        try:
            tags_list = [t.strip() for t in e_tags.split() if t.strip()]
            api.update_social_post(
                post_obj["id"],
                {
                    "platform": e_plat,
                    "best_posting_time": e_time.strip(),
                    "status": e_status,
                    "post_idea": e_idea.strip(),
                    "caption": e_caption.strip(),
                    "hashtags": tags_list,
                    "image_prompt": e_img.strip(),
                },
            )
            st.success("Social post updated!")
            st.rerun()
        except APIError as exc:
            st.error(str(exc))
