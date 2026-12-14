"""Module 2: AI Lead Scoring FastAPI router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Lead
from backend.schemas.lead import LeadOut
from backend.services.scoring_service import (
    get_model_info,
    rescore_all_leads,
    score_lead_instance,
    train_model_from_db,
)

router = APIRouter(prefix="/api/v1/scoring", tags=["AI Lead Scoring"])


@router.get("/model-info")
def scoring_model_info():
    """Return active Random Forest evaluation metrics, feature importances, and rules config."""
    return get_model_info()


@router.post("/score/{lead_id}")
def score_single_lead(lead_id: int, db: Session = Depends(get_db)):
    """Score one lead with Rules + Random Forest and persist the result."""
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Lead #{lead_id} not found.",
        )
    result = score_lead_instance(lead)
    db.commit()
    db.refresh(lead)
    return result


@router.post("/score-all")
def score_all(db: Session = Depends(get_db)):
    """Rescore all leads in the database using current rules config + ML model."""
    return rescore_all_leads(db)


@router.post("/retrain")
def retrain_model(
    rescore_after: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    """Retrain the scikit-learn RandomForestClassifier on current DB leads."""
    try:
        return train_model_from_db(db, rescore_after=rescore_after)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/call-today", response_model=list[LeadOut])
def call_today_priority_list(
    limit: int = Query(default=30, ge=1, le=200),
    min_score: int = Query(default=0, ge=0, le=100),
    business_vertical: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    """Return prioritized open leads (New, Contacted, Qualified) sorted by final_score desc."""
    query = db.query(Lead).filter(
        Lead.stage.in_(["New", "Contacted", "Qualified"]),
        Lead.final_score >= min_score,
    )
    if business_vertical and business_vertical != "All":
        query = query.filter(Lead.business_vertical == business_vertical)

    return (
        query.order_by(Lead.final_score.desc(), Lead.updated_at.desc())
        .limit(limit)
        .all()
    )
