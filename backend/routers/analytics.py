"""Module 7: Business Analytics Dashboard FastAPI router (KPIs, charts, AI insights, CSV/PDF export)."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.services.analytics_service import (
    build_csv_report,
    build_pdf_report,
    clear_analytics_cache,
    generate_ai_insights,
    get_analytics_overview,
)
from backend.services.marketing_service import get_or_create_business_profile

router = APIRouter(prefix="/api/v1/analytics", tags=["Business Analytics"])


class AIInsightsRequest(BaseModel):
    start_date: date | None = None
    end_date: date | None = None
    source: str | None = None
    campaign_id: int | None = None
    score_tier: str | None = None
    custom_question: str | None = Field(default=None, max_length=400)


@router.get("/overview")
def analytics_overview(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    source: str | None = Query(default=None),
    campaign_id: int | None = Query(default=None),
    score_tier: str | None = Query(default=None),
    granularity: str = Query(default="weekly", pattern="^(daily|weekly)$"),
    refresh: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    if refresh:
        clear_analytics_cache()
    return get_analytics_overview(
        db=db,
        start_date=start_date,
        end_date=end_date,
        source=source,
        campaign_id=campaign_id,
        score_tier=score_tier,
        granularity=granularity,
        bypass_cache=refresh,
    )


@router.post("/ai-insights")
def analytics_ai_insights(payload: AIInsightsRequest, db: Session = Depends(get_db)):
    overview = get_analytics_overview(
        db=db,
        start_date=payload.start_date,
        end_date=payload.end_date,
        source=payload.source,
        campaign_id=payload.campaign_id,
        score_tier=payload.score_tier,
    )
    return generate_ai_insights(
        db=db,
        overview=overview,
        custom_question=payload.custom_question,
    )


@router.get("/export/csv")
def export_analytics_csv(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    source: str | None = Query(default=None),
    campaign_id: int | None = Query(default=None),
    score_tier: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    overview = get_analytics_overview(
        db=db,
        start_date=start_date,
        end_date=end_date,
        source=source,
        campaign_id=campaign_id,
        score_tier=score_tier,
    )
    insights = generate_ai_insights(db=db, overview=overview)
    csv_bytes = build_csv_report(overview, insights)
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="growthpulse_analytics_report.csv"'},
    )


@router.get("/export/pdf")
def export_analytics_pdf(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    source: str | None = Query(default=None),
    campaign_id: int | None = Query(default=None),
    score_tier: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    overview = get_analytics_overview(
        db=db,
        start_date=start_date,
        end_date=end_date,
        source=source,
        campaign_id=campaign_id,
        score_tier=score_tier,
    )
    insights = generate_ai_insights(db=db, overview=overview)
    profile = get_or_create_business_profile(db)
    pdf_bytes = build_pdf_report(overview, insights, business_name=profile.business_name)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="growthpulse_analytics_summary.pdf"'},
    )
