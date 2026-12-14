import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st

from frontend.api_client import APIError, api
from frontend.ui_theme import render_brand_sidebar

st.set_page_config(
    page_title="Business Profile | AI Business Growth Platform",
    page_icon="🏢",
    layout="wide",
)
if render_brand_sidebar() is None:
    st.stop()

PRESETS = {
    "Indian Real Estate Developer": {
        "business_name": "Horizon Heights Realty",
        "industry": "Real Estate",
        "target_audience": "Salaried IT professionals, young families & NRI investors aged 28-45",
        "brand_voice": "Trustworthy, transparent, RERA-first, warm Indian property advisor",
        "products_services": "RERA-approved 2BHK & 3BHK Ready-to-Move Flats, Gated Plots, Zero-Brokerage Site Visits & Pre-Approved Home Loans",
        "city": "Pune",
        "languages": ["English", "Hinglish", "Hindi"],
    },
    "Indian Coaching Institute": {
        "business_name": "Apex Rankers Coaching Academy",
        "industry": "Coaching Institute",
        "target_audience": "Parents of Class 10-12 students, JEE/NEET & UPSC aspirants across Tier-1 & Tier-2 cities",
        "brand_voice": "Encouraging, result-oriented, disciplined academic mentor",
        "products_services": "2-Year JEE & NEET Classroom Foundation, Dropper Target Batches, Weekly Mock Analytics, Doubt Clinics & 75% Merit Scholarships",
        "city": "Kota",
        "languages": ["English", "Hinglish", "Hindi"],
    },
}

SAMPLE_BROCHURE_TXT = """Horizon Heights Realty — Baner & Wakad, Pune (Official Brochure & FAQ)
- RERA Registration: P52100048912 (100% RERA Approved, Clear Title)
- Configurations: 2BHK (780 sq.ft Carpet Area) starting ₹72 Lakh; 3BHK (1,085 sq.ft Carpet Area) starting ₹98 Lakh
- Possession: Ready-to-Move Tower A & Dec 2026 Tower B
- Bank Approvals: Pre-approved by SBI, HDFC, ICICI & Axis Bank (interest from 8.45% p.a.)
- Amenities: Rooftop solar, EV charging bays, 18,000 sq.ft clubhouse, kids play park, 5 mins to Hinjewadi Metro
- Weekend Offer: Zero brokerage + complimentary home loan eligibility desk every Saturday & Sunday 10 AM - 6 PM.
"""

st.title("🏢 Business Profile & Knowledge Base (RAG)")
st.caption(
    "Your Business Profile is automatically injected into every Content Marketing, Social Planner, "
    "and Marketing Campaign prompt so all AI outputs stay on-brand."
)

try:
    profile = api.get_business_profile()
    rag_status = api.list_rag_documents()
except APIError as exc:
    st.error(f"Backend unreachable: {exc}")
    st.stop()

# One-click presets
st.markdown("**Quick Presets (Indian SMB Demo):**")
p1, p2, p3 = st.columns([1.2, 1.2, 2.0])
if p1.button("🏘️ Load Real Estate Preset", width="stretch"):
    try:
        api.update_business_profile(PRESETS["Indian Real Estate Developer"])
        st.success("Loaded Real Estate Business Profile!")
        st.rerun()
    except APIError as exc:
        st.error(str(exc))

if p2.button("🎓 Load Coaching Institute Preset", width="stretch"):
    try:
        api.update_business_profile(PRESETS["Indian Coaching Institute"])
        st.success("Loaded Coaching Institute Business Profile!")
        st.rerun()
    except APIError as exc:
        st.error(str(exc))

p3.caption(f"Last updated: `{profile['updated_at'][:19].replace('T', ' ')} UTC`")

col_profile, col_rag = st.columns([1.35, 1.0])

with col_profile:
    st.subheader("Brand & Business Context")
    with st.form("business_profile_form"):
        b_name = st.text_input("Business Name *", value=profile["business_name"])
        r1, r2 = st.columns(2)
        b_industry = r1.text_input("Industry *", value=profile["industry"])
        b_city = r2.text_input("City / Market *", value=profile["city"])

        b_audience = st.text_area("Target Audience *", value=profile["target_audience"], height=80)
        b_voice = st.text_input("Brand Voice *", value=profile["brand_voice"])
        b_products = st.text_area("Products / Services *", value=profile["products_services"], height=90)
        b_langs = st.multiselect(
            "Languages Supported",
            options=["English", "Hinglish", "Hindi", "Marathi", "Gujarati", "Tamil", "Telugu", "Kannada"],
            default=[l for l in profile.get("languages", ["English", "Hinglish"]) if l],
        )

        if st.form_submit_button("💾 Save Business Profile", type="primary", width="stretch"):
            try:
                api.update_business_profile(
                    {
                        "business_name": b_name,
                        "industry": b_industry,
                        "target_audience": b_audience,
                        "brand_voice": b_voice,
                        "products_services": b_products,
                        "city": b_city,
                        "languages": b_langs or ["English"],
                    }
                )
                st.success("Business Profile saved! All AI prompts will now use this context.")
                st.rerun()
            except APIError as exc:
                st.error(str(exc))

with col_rag:
    st.subheader("📚 Business Documents (Optional RAG)")
    st.caption(
        f"Vector Engine: `{rag_status['backend']}`  •  "
        f"Docs: **{rag_status['documents_count']}**  •  "
        f"Indexed Chunks: **{rag_status['total_chunks']}**"
    )
    st.download_button(
        "⬇️ Download Sample Brochure TXT to Test RAG",
        data=SAMPLE_BROCHURE_TXT.encode("utf-8"),
        file_name="horizon_heights_brochure_faq.txt",
        mime="text/plain",
        width="stretch",
    )

    uploaded_doc = st.file_uploader(
        "Upload Brochure, Fee Sheet, or FAQ (.pdf or .txt)",
        type=["pdf", "txt"],
    )
    if uploaded_doc is not None:
        if st.button("📥 Index Document for RAG", type="primary", width="stretch"):
            with st.spinner("Extracting text, chunking, and indexing..."):
                try:
                    res = api.upload_rag_document(uploaded_doc.name, uploaded_doc.getvalue())
                    st.success(
                        f"Indexed `{res['filename']}` — {res['chunk_count']} chunks ({res['char_count']} chars)."
                    )
                    st.rerun()
                except APIError as exc:
                    st.error(str(exc))

    st.markdown("**Indexed Knowledge Documents:**")
    docs = rag_status.get("documents", [])
    if not docs:
        st.info("No documents uploaded yet. Upload a PDF/TXT brochure or FAQ so the AI Content Assistant stays factually grounded.")
    else:
        for d in docs:
            with st.container(border=True):
                dc1, dc2 = st.columns([3, 1])
                dc1.markdown(f"**{d['filename']}** (`{d['file_type'].upper()}` • {d['chunk_count']} chunks)")
                if d.get("preview_text"):
                    dc1.caption(d["preview_text"][:140] + "...")
                if dc2.button("🗑️", key=f"del_rag_{d['id']}", help="Remove document from RAG index"):
                    try:
                        api.delete_rag_document(d["id"])
                        st.rerun()
                    except APIError as exc:
                        st.error(str(exc))
