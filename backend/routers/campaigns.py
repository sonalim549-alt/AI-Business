"""Router for Module C: AI Marketing Campaign Generator & Follow-up Bridge."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import MarketingCampaign
from backend.schemas.marketing import (
    CampaignFollowupBridgeRequest,
    CampaignGenerateRequest,
    CampaignOut,
)
from backend.services.marketing_service import (
    create_followups_for_campaign_leads,
    generate_marketing_campaign,
)

router = APIRouter(prefix="/api/v1/campaigns", tags=["Marketing Campaigns"])


@router.post("/generate", response_model=CampaignOut, status_code=status.HTTP_201_CREATED)
def create_campaign(payload: CampaignGenerateRequest, db: Session = Depends(get_db)):
    return generate_marketing_campaign(db, payload)


@router.get("", response_model=list[CampaignOut])
def list_campaigns(
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
):
    q = db.query(MarketingCampaign)
    if status_filter and status_filter != "All":
        q = q.filter(MarketingCampaign.status == status_filter)
    return q.order_by(MarketingCampaign.created_at.desc(), MarketingCampaign.id.desc()).all()


@router.get("/{campaign_id}", response_model=CampaignOut)
def get_campaign(campaign_id: int, db: Session = Depends(get_db)):
    camp = db.query(MarketingCampaign).filter(MarketingCampaign.id == campaign_id).first()
    if not camp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Campaign #{campaign_id} not found.")
    return camp


@router.patch("/{campaign_id}/status", response_model=CampaignOut)
def update_campaign_status(
    campaign_id: int,
    new_status: str = Query(..., pattern="^(Draft|Active|Completed)$"),
    db: Session = Depends(get_db),
):
    camp = db.query(MarketingCampaign).filter(MarketingCampaign.id == campaign_id).first()
    if not camp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Campaign #{campaign_id} not found.")
    camp.status = new_status
    db.commit()
    db.refresh(camp)
    return camp


@router.delete("/{campaign_id}")
def delete_campaign(campaign_id: int, db: Session = Depends(get_db)):
    camp = db.query(MarketingCampaign).filter(MarketingCampaign.id == campaign_id).first()
    if not camp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Campaign #{campaign_id} not found.")
    db.delete(camp)
    db.commit()
    return {"deleted": True, "id": campaign_id}


@router.post("/{campaign_id}/create-followups")
def create_campaign_followups(
    campaign_id: int,
    payload: CampaignFollowupBridgeRequest,
    db: Session = Depends(get_db),
):
    """Draft campaign-aligned follow-up messages for matching active leads (Pending approval)."""
    camp = db.query(MarketingCampaign).filter(MarketingCampaign.id == campaign_id).first()
    if not camp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Campaign #{campaign_id} not found.")

    drafts = create_followups_for_campaign_leads(
        db=db,
        campaign=camp,
        channel=payload.channel,
        tone=payload.tone,
        language=payload.language,
        max_leads=payload.max_leads,
    )
    return {
        "campaign_id": camp.id,
        "campaign_name": camp.name,
        "created_count": len(drafts),
        "drafts": drafts,
        "message": f"Created {len(drafts)} campaign follow-up drafts awaiting approval in the Follow-ups module.",
    }
