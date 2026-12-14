"""Shared branding, theme CSS, and global Demo Mode sidebar for GrowthPilot AI."""

from __future__ import annotations

import streamlit as st

from frontend.api_client import API_BASE_URL, APIError, api
from frontend.backend_bootstrap import ensure_backend_running

APP_NAME = "AI Business Growth Platform"
TAGLINE = "Capture. Score. Follow up. Grow."

LOGO_SVG = """
<svg width="34" height="34" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect width="36" height="36" rx="10" fill="url(#gp_grad)"/>
  <path d="M9 24L15 17L19.5 20.5L26.5 11.5" stroke="white" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M21.5 11.5H26.5V16.5" stroke="white" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
  <defs>
    <linearGradient id="gp_grad" x1="0" y1="0" x2="36" y2="36" gradientUnits="userSpaceOnUse">
      <stop stop-color="#0F766E"/>
      <stop offset="1" stop-color="#0284C7"/>
    </linearGradient>
  </defs>
</svg>
"""

CUSTOM_CSS = """
<style>
.gp-hero {
    background: linear-gradient(135deg, #0F766E 0%, #0369A1 100%);
    color: #FFFFFF;
    padding: 1.4rem 1.8rem;
    border-radius: 14px;
    margin-bottom: 1.1rem;
    box-shadow: 0 8px 24px rgba(15, 118, 110, 0.16);
}
.gp-hero h1 {
    color: #FFFFFF !important;
    margin: 0 0 0.2rem 0 !important;
    font-size: 1.95rem !important;
}
.gp-hero p {
    color: rgba(255, 255, 255, 0.92);
    margin: 0;
    font-size: 1.02rem;
}
.gp-tagline {
    display: inline-block;
    background: rgba(255, 255, 255, 0.18);
    padding: 0.22rem 0.7rem;
    border-radius: 999px;
    font-weight: 600;
    font-size: 0.85rem;
    letter-spacing: 0.03em;
    margin-bottom: 0.55rem;
}
.gp-sidebar-brand {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 0.4rem 0 0.6rem 0;
    border-bottom: 1px solid #E2E8F0;
    margin-bottom: 0.75rem;
}
.gp-sidebar-title {
    font-weight: 800;
    font-size: 1.15rem;
    color: #0F172A;
    line-height: 1.1;
}
.gp-sidebar-tag {
    font-size: 0.74rem;
    color: #0F766E;
    font-weight: 600;
}
div[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 0.7rem 0.9rem;
}
</style>
"""


def inject_theme() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def render_brand_sidebar() -> dict | None:
    """Render consistent GrowthPilot AI branding, Demo Mode toggle, and Reset button in sidebar."""
    inject_theme()
    ensure_backend_running(API_BASE_URL)

    with st.sidebar:
        st.markdown(
            f"""
            <div class="gp-sidebar-brand">
                {LOGO_SVG}
                <div>
                    <div class="gp-sidebar-title">{APP_NAME}</div>
                    <div class="gp-sidebar-tag">{TAGLINE}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        health = None
        try:
            health = api.health()
            st.success(f"API Connected • {health['leads_in_db']} leads")
        except APIError as exc:
            st.error("Backend API Offline")
            st.caption(f"Run `uvicorn backend.main:app --reload` ({exc})")
            return None

        # Show Admin Passcode box ONLY when APP_ADMIN_PASSWORD is configured (invisible during open hackathon demos)
        admin_pw = None
        if health.get("admin_protected"):
            admin_pw = st.text_input(
                "🔒 Admin Passcode",
                type="password",
                key="global_admin_pw",
                help="Required only for resetting demo data or disabling Demo Mode.",
            )

        # Global Demo Mode Toggle synced with backend
        backend_demo = bool(health.get("demo_mode", True))
        demo_on = st.toggle(
            "🧪 Demo Mode",
            value=backend_demo,
            key="global_demo_mode_toggle",
            help=(
                "Demo Mode uses rich seed data, guaranteed fallback AI outputs when offline/API-limited, "
                "and simulated Email/WhatsApp sending."
            ),
        )
        if demo_on != backend_demo:
            try:
                api.set_demo_mode(demo_on, admin_password=admin_pw)
                st.toast(f"Demo Mode {'ON' if demo_on else 'OFF'}")
                st.rerun()
            except APIError as exc:
                st.error(str(exc))

        st.caption(f"AI Engine: `{health.get('llm_mode', 'fallback')}`")

        # Reset Demo Data button
        if st.button("🔄 Reset Demo Data", width="stretch", key="global_reset_demo_btn"):
            with st.spinner("Resetting 6-month demo data & retraining ML model..."):
                try:
                    res = api.reset_demo_data(admin_password=admin_pw)
                    st.cache_data.clear()
                    st.success(
                        f"Reset complete! {res['leads_seeded']} leads loaded "
                        f"(ML Acc: {res['model_accuracy'] * 100:.1f}%)."
                    )
                    st.rerun()
                except APIError as exc:
                    st.error(str(exc))

    return health


def safe_page_link(page_path: str, label: str, icon: str = "➡️") -> None:
    try:
        st.page_link(page_path, label=label, icon=icon, width="stretch")
    except Exception:
        st.caption(f"{icon} Open **{label}** from the left sidebar.")
