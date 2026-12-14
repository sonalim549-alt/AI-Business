import hmac
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import get_db, init_db
from backend.logging_config import LOG_FILE, logger
from backend.models import BlogContent, FollowUpMessage, Lead, MarketingCampaign, SocialPost
from backend.routers.analytics import router as analytics_router
from backend.routers.campaigns import router as campaigns_router
from backend.routers.content import router as content_router
from backend.routers.followups import router as followups_router
from backend.routers.leads import router as leads_router
from backend.routers.scoring import router as scoring_router
from backend.services.analytics_service import clear_analytics_cache
from backend.services.followup_service import (
    scan_and_flag_no_reply_leads,
    start_followup_scheduler,
    stop_followup_scheduler,
)
from backend.services.llm_service import is_demo_mode, set_demo_mode
from backend.services.scoring_service import train_model_from_db

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("Starting %s", settings.app_name)
    init_db()
    start_followup_scheduler()
    try:
        yield
    finally:
        stop_followup_scheduler()
        logger.info("Shutdown complete for %s", settings.app_name)


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="AI Business Growth Platform — Capture. Score. Follow up. Grow. Built for Indian SMBs.",
    lifespan=lifespan,
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected server error occurred. Check logs/growthpilot.log for details."},
    )


class DemoModePayload(BaseModel):
    enabled: bool

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Sliding-window per-IP rate limiter + standard HTTP security headers
_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    # Skip health probes so uptime monitors/bootstrap checks never trip rate limits
    if request.url.path not in ("/", "/api/v1/health"):
        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        window = 60.0
        bucket = _RATE_BUCKETS[client_ip]
        while bucket and now - bucket[0] > window:
            bucket.popleft()
        if len(bucket) >= settings.rate_limit_per_minute:
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please wait a moment and try again."},
            )
        bucket.append(now)

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return response


def _verify_optional_admin(x_admin_password: str | None) -> None:
    """Enforce admin password ONLY if APP_ADMIN_PASSWORD is set in env/secrets."""
    configured = settings.app_admin_password.strip()
    if not configured:
        return
    provided = (x_admin_password or "").strip()
    if not hmac.compare_digest(provided, configured):
        raise HTTPException(
            status_code=403,
            detail="Admin password required for this action. Enter it in the sidebar or leave APP_ADMIN_PASSWORD unset.",
        )

app.include_router(leads_router)
app.include_router(scoring_router)
app.include_router(followups_router)
app.include_router(content_router)
app.include_router(campaigns_router)
app.include_router(analytics_router)


def _active_llm_mode() -> str:
    if is_demo_mode():
        return "demo_mode (fast fallback templates & simulated sends)"
    provider = settings.llm_provider.lower().strip()
    if provider == "gemini" and settings.gemini_api_key and not settings.gemini_api_key.startswith("your_"):
        return f"gemini ({settings.gemini_model})"
    if provider == "openai" and settings.openai_api_key and not settings.openai_api_key.startswith("your_"):
        return f"openai ({settings.openai_model})"
    return "fallback (configure GEMINI_API_KEY or OPENAI_API_KEY in .env)"


@app.get("/", tags=["System"])
def root():
    return {
        "app": settings.app_name,
        "tagline": "Capture. Score. Follow up. Grow.",
        "docs": "/docs",
        "health": "/api/v1/health",
    }


@app.get("/api/v1/health", tags=["System"])
def health_check(db: Session = Depends(get_db)):
    lead_count = db.query(func.count(Lead.id)).scalar() or 0
    model_path = Path("ml/artifacts/lead_rf_model.joblib")
    return {
        "status": "ok",
        "app": settings.app_name,
        "database": "connected",
        "leads_in_db": lead_count,
        "demo_mode": is_demo_mode(),
        "admin_protected": bool(settings.app_admin_password.strip()),
        "llm_mode": _active_llm_mode(),
        "ml_model_ready": model_path.exists(),
        "log_file": str(LOG_FILE),
    }


@app.post("/api/v1/system/demo-mode", tags=["System"])
def toggle_demo_mode(
    payload: DemoModePayload,
    x_admin_password: str | None = Header(default=None),
):
    """Enable or disable runtime Demo Mode (safe fallbacks + simulated sends)."""
    if not payload.enabled:
        _verify_optional_admin(x_admin_password)
    enabled = set_demo_mode(payload.enabled)
    return {
        "demo_mode": enabled,
        "llm_mode": _active_llm_mode(),
        "message": f"Demo Mode {'enabled' if enabled else 'disabled'}.",
    }


@app.post("/api/v1/system/reset-demo", tags=["System"])
def reset_demo_data(
    db: Session = Depends(get_db),
    x_admin_password: str | None = Header(default=None),
):
    """Re-seed rich 6-month Indian SMB demo data, retrain Random Forest, and refresh reminders."""
    _verify_optional_admin(x_admin_password)
    try:
        from scripts.seed_data import seed_database

        seed_database(reset=True)
        train_res = train_model_from_db(db, rescore_after=True)
        scan_res = scan_and_flag_no_reply_leads(db=db, days_threshold=3)
        clear_analytics_cache()
        logger.info(
            "Demo data reset complete: %s leads rescored, %s flagged for attention.",
            train_res["rescore_summary"]["total_rescored"],
            scan_res["flagged_count"],
        )
        return {
            "status": "reset_complete",
            "leads_seeded": train_res["rescore_summary"]["total_rescored"],
            "tier_counts": train_res["rescore_summary"]["tier_counts"],
            "model_accuracy": train_res["metrics"]["accuracy"],
            "needs_attention_flagged": scan_res["flagged_count"],
        }
    except Exception as exc:
        logger.exception("Reset demo data failed: %s", exc)
        return JSONResponse(status_code=500, content={"detail": f"Reset failed: {exc}"})


@app.get("/api/v1/summary", tags=["System"])
def platform_summary(db: Session = Depends(get_db)):
    total_leads = db.query(func.count(Lead.id)).scalar() or 0
    total_followups = db.query(func.count(FollowUpMessage.id)).scalar() or 0
    total_blogs = db.query(func.count(BlogContent.id)).scalar() or 0
    total_social = db.query(func.count(SocialPost.id)).scalar() or 0
    total_campaigns = db.query(func.count(MarketingCampaign.id)).scalar() or 0

    stage_rows = db.query(Lead.stage, func.count(Lead.id)).group_by(Lead.stage).all()
    vertical_rows = (
        db.query(Lead.business_vertical, func.count(Lead.id))
        .group_by(Lead.business_vertical)
        .all()
    )
    tier_rows = db.query(Lead.score_tier, func.count(Lead.id)).group_by(Lead.score_tier).all()
    source_rows = db.query(Lead.source, func.count(Lead.id)).group_by(Lead.source).all()

    recent_leads = (
        db.query(Lead)
        .order_by(Lead.created_at.desc())
        .limit(12)
        .all()
    )

    return {
        "counts": {
            "leads": total_leads,
            "followups": total_followups,
            "blogs": total_blogs,
            "social_posts": total_social,
            "campaigns": total_campaigns,
        },
        "by_stage": {stage: count for stage, count in stage_rows},
        "by_vertical": {vertical: count for vertical, count in vertical_rows},
        "by_tier": {tier: count for tier, count in tier_rows},
        "by_source": {source: count for source, count in source_rows},
        "recent_leads": [
            {
                "id": l.id,
                "name": l.name,
                "city": l.city,
                "business_vertical": l.business_vertical,
                "source": l.source,
                "stage": l.stage,
                "budget": l.budget,
                "urgency": l.urgency,
                "need": l.need,
                "final_score": l.final_score,
                "score_tier": l.score_tier,
                "phone": l.phone,
            }
            for l in recent_leads
        ],
    }
