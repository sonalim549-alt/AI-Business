"""Auto-bootstrap embedded FastAPI backend for single-command / Streamlit Community Cloud deploys.

When deployed on Streamlit Community Cloud (which only executes `streamlit run frontend/app.py`),
this helper:
1. Bridges Streamlit Cloud `st.secrets` into environment variables so `backend/config.py` reads them.
2. Checks if `API_BASE_URL` is already reachable (preserving normal local 2-terminal dev workflow).
3. If pointing at localhost and not yet running:
   - Initializes SQLite and seeds the 6-month Indian SMB demo dataset if the DB is empty.
   - Trains the Random Forest lead scoring model if `ml/artifacts/lead_rf_model.joblib` is missing.
   - Starts FastAPI (`uvicorn.Server`) cleanly in a background daemon thread on 127.0.0.1:8000.
"""

from __future__ import annotations

import os
import threading
import time
from pathlib import Path
from urllib.parse import urlparse

import requests
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent


def _sync_streamlit_secrets_to_env() -> None:
    """Copy top-level string/bool/number secrets from Streamlit Cloud into os.environ."""
    try:
        for key, value in st.secrets.items():
            if isinstance(value, (str, int, float, bool)) and key not in os.environ:
                os.environ[str(key)] = str(value)
    except Exception:
        # No secrets.toml present locally — totally fine
        pass


def _is_health_ok(base_url: str, timeout: float = 1.5) -> bool:
    try:
        resp = requests.get(f"{base_url.rstrip('/')}/health", timeout=timeout)
        return resp.ok
    except Exception:
        return False


def _is_local_api(base_url: str) -> bool:
    host = (urlparse(base_url).hostname or "").lower()
    return host in ("127.0.0.1", "localhost", "0.0.0.0")


@st.cache_resource(show_spinner="Starting AI Business Growth Platform engine (first boot seeds demo data & ML model)...")
def ensure_backend_running(base_url: str) -> dict[str, str]:
    """Ensure FastAPI backend is reachable, starting an embedded server on localhost if needed."""
    _sync_streamlit_secrets_to_env()

    if _is_health_ok(base_url):
        return {"mode": "external", "status": "ok"}

    if not _is_local_api(base_url):
        return {"mode": "remote_unreachable", "status": "error"}

    # Ensure DB is initialized & seeded if empty, and ML model is trained if missing
    from backend.database import SessionLocal, init_db
    from backend.models import Lead
    from backend.services.scoring_service import MODEL_PATH, train_model_from_db

    init_db()
    db = SessionLocal()
    try:
        lead_count = db.query(Lead).count()
    finally:
        db.close()

    if lead_count == 0:
        from scripts.seed_data import seed_database

        seed_database(reset=False)

    if not MODEL_PATH.exists():
        db = SessionLocal()
        try:
            train_model_from_db(db, rescore_after=True)
        finally:
            db.close()

    # Launch Uvicorn in a daemon thread (without signal handlers since it's a worker thread)
    import uvicorn
    from backend.main import app as fastapi_app

    parsed = urlparse(base_url)
    port = parsed.port or 8000

    config = uvicorn.Config(
        app=fastapi_app,
        host="127.0.0.1",
        port=port,
        log_level="warning",
    )
    server = uvicorn.Server(config)
    server.install_signal_handlers = lambda: None  # type: ignore[method-assign]

    thread = threading.Thread(target=server.run, daemon=True, name="growthpilot-embedded-api")
    thread.start()

    # Wait up to 20 seconds for FastAPI lifespan + APScheduler to report healthy
    for _ in range(40):
        if _is_health_ok(base_url, timeout=1.0):
            return {"mode": "embedded", "status": "ok"}
        time.sleep(0.5)

    return {"mode": "embedded_timeout", "status": "error"}
