"""Module 3: Automated Follow-up Assistant FastAPI router."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from backend.database import get_db
from backend.models import FollowUpMessage, Lead
from backend.schemas.followup import (
    FollowUpApproveRequest,
    FollowUpDraftRequest,
    FollowUpOut,
    FollowUpRejectRequest,
    FollowUpUpdateRequest,
    NeedsAttentionLeadOut,
    SequenceCreateRequest,
    SimulateReplyRequest,
)
from backend.services.followup_service import (
    approve_and_optionally_send,
    create_sequence_for_lead,
    create_single_draft,
    get_scheduler_status,
    scan_and_flag_no_reply_leads,
    simulate_lead_reply,
)

router = APIRouter(prefix="/api/v1/followups", tags=["Automated Follow-ups"])


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _serialize_followup(fu: FollowUpMessage) -> FollowUpOut:
    lead = fu.lead
    return FollowUpOut(
        id=fu.id,
        lead_id=fu.lead_id,
        lead_name=lead.name if lead else None,
        lead_phone=lead.phone if lead else None,
        lead_email=lead.email if lead else None,
        lead_stage=lead.stage if lead else None,
        lead_score_tier=lead.score_tier if lead else None,
        lead_final_score=lead.final_score if lead else None,
        lead_vertical=lead.business_vertical if lead else None,
        channel=fu.channel,
        subject=fu.subject,
        message_body=fu.message_body,
        status=fu.status,
        tone=fu.tone,
        language=fu.language,
        sequence_step=fu.sequence_step,
        sequence_label=fu.sequence_label,
        delivery_mode=fu.delivery_mode,
        delivery_note=fu.delivery_note,
        generation_mode=fu.generation_mode,
        lead_stage_snapshot=fu.lead_stage_snapshot,
        lead_score_snapshot=fu.lead_score_snapshot,
        due_at=fu.due_at,
        approved_at=fu.approved_at,
        sent_at=fu.sent_at,
        created_at=fu.created_at,
    )


@router.get("/status")
def followup_system_status(db: Session = Depends(get_db)):
    """Return scheduler status, channel config, and tab badge counts."""
    end_of_today = utcnow() + timedelta(hours=24)
    today_tasks = (
        db.query(FollowUpMessage)
        .filter(
            FollowUpMessage.status.in_(["Pending", "Approved"]),
            (FollowUpMessage.due_at.is_(None)) | (FollowUpMessage.due_at <= end_of_today),
        )
        .count()
    )
    pending_count = (
        db.query(FollowUpMessage)
        .filter(FollowUpMessage.status.in_(["Pending", "Approved"]))
        .count()
    )
    sent_count = db.query(FollowUpMessage).filter(FollowUpMessage.status == "Sent").count()
    skipped_count = db.query(FollowUpMessage).filter(FollowUpMessage.status == "Skipped").count()
    needs_attention_count = db.query(Lead).filter(Lead.needs_attention.is_(True)).count()

    return {
        **get_scheduler_status(),
        "counts": {
            "today_tasks": today_tasks,
            "awaiting_approval": pending_count,
            "sent": sent_count,
            "skipped": skipped_count,
            "needs_attention": needs_attention_count,
        },
    }


@router.get("", response_model=list[FollowUpOut])
def list_followups(
    status_filter: str | None = Query(default=None, alias="status"),
    lead_id: int | None = Query(default=None),
    due_today: bool = Query(default=False),
    limit: int = Query(default=200, ge=1, le=500),
    db: Session = Depends(get_db),
):
    query = db.query(FollowUpMessage).options(joinedload(FollowUpMessage.lead))
    if status_filter:
        statuses = [s.strip() for s in status_filter.split(",") if s.strip()]
        query = query.filter(FollowUpMessage.status.in_(statuses))
    if lead_id is not None:
        query = query.filter(FollowUpMessage.lead_id == lead_id)
    if due_today:
        cutoff = utcnow() + timedelta(hours=24)
        query = query.filter(
            FollowUpMessage.status.in_(["Pending", "Approved"]),
            (FollowUpMessage.due_at.is_(None)) | (FollowUpMessage.due_at <= cutoff),
        )
        items = query.order_by(FollowUpMessage.due_at.asc(), FollowUpMessage.id.desc()).limit(limit).all()
    else:
        items = query.order_by(FollowUpMessage.created_at.desc(), FollowUpMessage.id.desc()).limit(limit).all()

    return [_serialize_followup(item) for item in items]


@router.post("/draft", response_model=FollowUpOut, status_code=status.HTTP_201_CREATED)
def draft_followup(payload: FollowUpDraftRequest, db: Session = Depends(get_db)):
    """Generate a personalized AI follow-up draft (saved as Pending until approved)."""
    lead = db.query(Lead).filter(Lead.id == payload.lead_id).first()
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Lead #{payload.lead_id} not found.")

    fu = create_single_draft(
        db=db,
        lead=lead,
        channel=payload.channel,
        tone=payload.tone,
        language=payload.language,
        custom_context=payload.custom_context,
    )
    fu.lead = lead
    return _serialize_followup(fu)


@router.post("/sequence", response_model=list[FollowUpOut], status_code=status.HTTP_201_CREATED)
def generate_sequence(payload: SequenceCreateRequest, db: Session = Depends(get_db)):
    """Auto-create score-tiered follow-up sequence (Hot: 1h/D1/D3, Warm: D1/D4/D7, Cold: D3/D10)."""
    lead = db.query(Lead).filter(Lead.id == payload.lead_id).first()
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Lead #{payload.lead_id} not found.")

    items = create_sequence_for_lead(
        db=db,
        lead=lead,
        channel=payload.channel,
        tone=payload.tone,
        language=payload.language,
        replace_pending=payload.replace_pending,
    )
    for item in items:
        item.lead = lead
    return [_serialize_followup(item) for item in items]


@router.put("/{followup_id}", response_model=FollowUpOut)
def update_followup_draft(
    followup_id: int,
    payload: FollowUpUpdateRequest,
    db: Session = Depends(get_db),
):
    """Edit a Pending or Approved draft before sending."""
    fu = (
        db.query(FollowUpMessage)
        .options(joinedload(FollowUpMessage.lead))
        .filter(FollowUpMessage.id == followup_id)
        .first()
    )
    if not fu:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Follow-up #{followup_id} not found.")
    if fu.status == "Sent":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot edit a message that has already been sent.",
        )

    if payload.channel is not None:
        fu.channel = payload.channel
    if payload.subject is not None:
        fu.subject = payload.subject.strip() or None
    fu.message_body = payload.message_body.strip()
    if payload.due_at is not None:
        fu.due_at = payload.due_at

    db.commit()
    db.refresh(fu)
    return _serialize_followup(fu)


@router.post("/{followup_id}/approve", response_model=FollowUpOut)
def approve_followup(
    followup_id: int,
    payload: FollowUpApproveRequest,
    db: Session = Depends(get_db),
):
    """Approve a draft (and optionally send immediately via SMTP, Twilio WhatsApp, or Simulated mode)."""
    fu = (
        db.query(FollowUpMessage)
        .options(joinedload(FollowUpMessage.lead))
        .filter(FollowUpMessage.id == followup_id)
        .first()
    )
    if not fu:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Follow-up #{followup_id} not found.")
    if fu.status == "Sent":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This follow-up was already sent.")
    if fu.status == "Skipped":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot approve a rejected/skipped draft.")

    updated = approve_and_optionally_send(
        db=db,
        fu=fu,
        send_now=payload.send_now,
        demo_mode=payload.demo_mode,
    )
    updated.lead = db.query(Lead).filter(Lead.id == updated.lead_id).first()
    return _serialize_followup(updated)


@router.post("/{followup_id}/reject", response_model=FollowUpOut)
def reject_followup(
    followup_id: int,
    payload: FollowUpRejectRequest | None = None,
    db: Session = Depends(get_db),
):
    """Reject / Skip a pending draft so it will not be sent."""
    fu = (
        db.query(FollowUpMessage)
        .options(joinedload(FollowUpMessage.lead))
        .filter(FollowUpMessage.id == followup_id)
        .first()
    )
    if not fu:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Follow-up #{followup_id} not found.")
    if fu.status == "Sent":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot reject an already-sent message.")

    fu.status = "Skipped"
    fu.delivery_note = (payload.reason.strip() if payload and payload.reason else "Rejected by user during review.")
    db.commit()
    db.refresh(fu)
    return _serialize_followup(fu)


@router.get("/needs-attention", response_model=list[NeedsAttentionLeadOut])
def get_needs_attention_leads(
    limit: int = Query(default=100, ge=1, le=300),
    db: Session = Depends(get_db),
):
    """Return leads flagged by the 3-day no-reply APScheduler job, sorted by score desc."""
    now = utcnow()
    leads = (
        db.query(Lead)
        .filter(Lead.needs_attention.is_(True))
        .order_by(Lead.final_score.desc(), Lead.last_contacted_at.asc())
        .limit(limit)
        .all()
    )

    out: list[NeedsAttentionLeadOut] = []
    for lead in leads:
        ref_time = lead.last_contacted_at or lead.created_at
        days_waiting = max(0, (now - ref_time).days) if ref_time else 0
        out.append(
            NeedsAttentionLeadOut(
                id=lead.id,
                name=lead.name,
                phone=lead.phone,
                email=lead.email,
                city=lead.city,
                business_vertical=lead.business_vertical,
                stage=lead.stage,
                budget=lead.budget,
                need=lead.need,
                final_score=lead.final_score,
                score_tier=lead.score_tier,
                last_contacted_at=lead.last_contacted_at,
                last_replied_at=lead.last_replied_at,
                days_waiting=days_waiting,
                attention_reason=lead.attention_reason,
            )
        )
    return out


@router.post("/reminders/run-check")
def run_reminder_check_now(
    days_threshold: int = Query(default=3, ge=1, le=30),
    db: Session = Depends(get_db),
):
    """Trigger the 3-day no-reply reminder scanner immediately."""
    return scan_and_flag_no_reply_leads(db=db, days_threshold=days_threshold)


@router.post("/leads/{lead_id}/simulate-reply")
def simulate_reply_endpoint(
    lead_id: int,
    payload: SimulateReplyRequest,
    db: Session = Depends(get_db),
):
    """Simulate an incoming reply from a lead (clears Needs Attention, logs timeline & rescores)."""
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Lead #{lead_id} not found.")

    updated = simulate_lead_reply(
        db=db,
        lead=lead,
        channel=payload.channel,
        reply_text=payload.reply_text,
    )
    return {
        "lead_id": updated.id,
        "name": updated.name,
        "needs_attention": updated.needs_attention,
        "replies_count": updated.replies_count,
        "final_score": updated.final_score,
        "score_tier": updated.score_tier,
        "message": f"Simulated {payload.channel} reply recorded for {updated.name}; cleared from Needs Attention.",
    }
