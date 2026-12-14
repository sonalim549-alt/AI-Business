import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st

from frontend.api_client import APIError, api
from frontend.ui_theme import render_brand_sidebar

st.set_page_config(
    page_title="AI Content Marketing | AI Business Growth Platform",
    page_icon="✍️",
    layout="wide",
)
if render_brand_sidebar() is None:
    st.stop()

CONTENT_TYPES = ["Blog Post", "Email Newsletter", "Landing Page Copy", "Ad Copy"]
TONES = ["Professional", "Friendly", "Persuasive", "Urgent", "Authoritative"]
LANGUAGES = ["English", "Hindi", "Hinglish"]

st.title("✍️ AI Content Marketing Assistant")
st.caption(
    "Generate SEO-ready blogs, newsletters, landing page copy & ad copy grounded in your "
    "Business Profile and optional RAG documents — with LinkedIn, Instagram & WhatsApp rewrites."
)

try:
    profile = api.get_business_profile()
    rag_status = api.list_rag_documents()
except APIError as exc:
    st.error(f"Backend unreachable: {exc}")
    st.stop()

st.info(
    f"**Active Brand Context:** {profile['business_name']} ({profile['industry']}, {profile['city']})  •  "
    f"Voice: _{profile['brand_voice']}_  •  "
    f"**RAG Docs Indexed:** {rag_status['documents_count']} ({rag_status['total_chunks']} chunks)"
)

# Optional quick RAG document upload right inside Content Marketing
with st.expander("📎 Upload Brochure / FAQ (.pdf or .txt) for Factual RAG Grounding"):
    u_file = st.file_uploader("Upload PDF or TXT", type=["pdf", "txt"], key="content_rag_upload")
    if u_file is not None and st.button("Index for Content RAG", key="content_rag_btn"):
        try:
            res = api.upload_rag_document(u_file.name, u_file.getvalue())
            st.success(f"Indexed {res['filename']} ({res['chunk_count']} chunks)!")
            st.rerun()
        except APIError as exc:
            st.error(str(exc))

# Input Form
with st.form("content_gen_form"):
    topic = st.text_input(
        "Topic / Campaign Focus *",
        value=st.session_state.get(
            "content_topic",
            f"Complete Guide to {profile['products_services'].split(',')[0].strip()} in {profile['city']}",
        ),
        placeholder="e.g., First-Time 3BHK Homebuyer Checklist in Pune / How to Crack NEET in 1 Year",
    )
    c1, c2, c3, c4 = st.columns([1.2, 1.0, 1.0, 1.2])
    content_type = c1.selectbox("Content Type", CONTENT_TYPES)
    tone = c2.selectbox("Tone", TONES)
    language = c3.selectbox("Language", LANGUAGES)
    use_rag = c4.checkbox(
        f"Use RAG Docs ({rag_status['documents_count']} indexed)",
        value=rag_status["documents_count"] > 0,
    )
    submitted = st.form_submit_button("✨ Generate Content Asset", type="primary", width="stretch")

if submitted:
    if len(topic.strip()) < 3:
        st.warning("Please enter a topic (at least 3 characters).")
    else:
        st.session_state["content_topic"] = topic.strip()
        with st.spinner("Generating SEO keywords, outline, draft, meta tags & social rewrites..."):
            try:
                result = api.generate_content(
                    {
                        "topic": topic.strip(),
                        "content_type": content_type,
                        "tone": tone,
                        "language": language,
                        "use_rag": use_rag,
                        "action": "generate",
                    }
                )
                st.session_state["current_content_asset"] = result
            except APIError as exc:
                st.error(str(exc))

asset = st.session_state.get("current_content_asset")

if asset:
    st.divider()

    # Action Toolbar: Regenerate, Shorten, Make More Persuasive, Save to Library
    b1, b2, b3, b4 = st.columns(4)

    def _transform(action_name: str, label: str) -> None:
        with st.spinner(f"{label}..."):
            try:
                updated = api.generate_content(
                    {
                        "topic": asset["topic"],
                        "content_type": asset["content_type"],
                        "tone": asset["tone"],
                        "language": asset["language"],
                        "use_rag": bool(asset.get("rag_sources")),
                        "action": action_name,
                        "existing_draft": asset["full_draft"],
                    }
                )
                st.session_state["current_content_asset"] = updated
                st.rerun()
            except APIError as exc:
                st.error(str(exc))

    if b1.button("🔄 Regenerate", width="stretch"):
        _transform("regenerate", "Regenerating fresh version")
    if b2.button("✂️ Shorten", width="stretch"):
        _transform("shorten", "Shortening draft")
    if b3.button("🔥 Make it more persuasive", width="stretch"):
        _transform("more_persuasive", "Boosting persuasiveness")
    if b4.button("💾 Save to library", type="primary", width="stretch"):
        try:
            outline_str = (
                "\n".join(asset["outline"])
                if isinstance(asset["outline"], list)
                else str(asset["outline"])
            )
            saved = api.save_content_to_library(
                {
                    "topic": asset["topic"],
                    "content_type": asset["content_type"],
                    "tone": asset["tone"],
                    "language": asset["language"],
                    "seo_keywords": asset["seo_keywords"],
                    "outline": outline_str,
                    "draft": asset["full_draft"],
                    "meta_title": asset["meta_title"],
                    "meta_description": asset["meta_description"],
                    "channel_rewrites": asset["channel_rewrites"],
                    "rag_sources": asset.get("rag_sources", []),
                    "generation_mode": asset.get("generation_mode"),
                }
            )
            st.success(f"Saved Content #{saved['id']} to Content Library!")
        except APIError as exc:
            st.error(str(exc))

    st.caption(
        f"Type: **{asset['content_type']}**  •  Tone: **{asset['tone']}**  •  "
        f"Language: **{asset['language']}**  •  Engine: `{asset.get('generation_mode')}`"
    )

    if asset.get("rag_sources"):
        st.success(f"📚 Grounded in uploaded documents: {', '.join(asset['rag_sources'])}")

    left_col, right_col = st.columns([1.6, 1.0])

    with left_col:
        st.subheader("📄 Full Draft")
        st.markdown(asset["full_draft"])

        st.subheader("🧭 Structured Outline")
        for line in asset["outline"]:
            st.markdown(f"- {line}")

    with right_col:
        st.subheader("🔍 SEO Metadata & Keywords")
        with st.container(border=True):
            st.markdown(f"**Meta Title:** {asset['meta_title']}")
            st.markdown(f"**Meta Description:** {asset['meta_description']}")
            st.markdown("**SEO Keywords:** " + "  ".join(f"`{kw}`" for kw in asset["seo_keywords"]))

        st.subheader("📣 Channel Rewrites")
        rewrites = asset.get("channel_rewrites", {})
        with st.container(border=True):
            st.markdown("**💼 LinkedIn**")
            st.write(rewrites.get("linkedin", "—"))
        with st.container(border=True):
            st.markdown("**📸 Instagram**")
            st.write(rewrites.get("instagram", "—"))
        with st.container(border=True):
            st.markdown("**💬 WhatsApp**")
            st.write(rewrites.get("whatsapp", "—"))
