"""Module 1: Intelligent Lead Management router."""

from __future__ import annotations

import csv
import io
import re
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Lead, LeadActivity
from backend.schemas.lead import (
    CSVImportDuplicate,
    CSVImportError,
    CSVImportResponse,
    LeadActivityCreate,
    LeadActivityOut,
    LeadCreate,
    LeadDetailOut,
    LeadListResponse,
    LeadOut,
    LeadStageUpdate,
    LeadUpdate,
    MessageExtractRequest,
    MessageExtractResponse,
)
from backend.services.llm_service import extract_lead_from_message
from backend.services.scoring_service import score_lead_instance

router = APIRouter(prefix="/api/v1/leads", tags=["Leads"])

VALID_STAGES = ["New", "Contacted", "Qualified", "Won", "Lost"]
VALID_URGENCIES = ["Low", "Medium", "High"]
VALID_VERTICALS = ["Real Estate", "Coaching Institute"]


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def normalize_email(email: str | None) -> str | None:
    if not email:
        return None
    cleaned = email.strip().lower()
    return cleaned or None


def normalize_phone_digits(phone: str | None) -> str | None:
    if not phone:
        return None
    digits = re.sub(r"\D", "", phone)
    if len(digits) >= 10:
        return digits[-10:]
    return digits if len(digits) >= 7 else None


def find_duplicate_lead(
    db: Session,
    email: str | None,
    phone: str | None,
    exclude_lead_id: int | None = None,
) -> tuple[Lead | None, str | None]:
    """Detect existing duplicate lead by normalized email or 10-digit phone."""
    norm_email = normalize_email(email)
    norm_phone = normalize_phone_digits(phone)

    if norm_email:
        q = db.query(Lead).filter(func.lower(Lead.email) == norm_email)
        if exclude_lead_id is not None:
            q = q.filter(Lead.id != exclude_lead_id)
        match = q.first()
        if match:
            return match, f"Duplicate email ({norm_email}) matches Lead #{match.id} ({match.name})"

    if norm_phone:
        q = db.query(Lead).filter(Lead.phone.isnot(None))
        if exclude_lead_id is not None:
            q = q.filter(Lead.id != exclude_lead_id)
        for existing in q.all():
            if normalize_phone_digits(existing.phone) == norm_phone:
                return existing, f"Duplicate phone ({phone}) matches Lead #{existing.id} ({existing.name})"

    return None, None


def apply_baseline_score(lead: Lead) -> None:
    """Auto-score lead with Rules + Random Forest hybrid scoring engine."""
    score_lead_instance(lead)


def log_activity(db: Session, lead_id: int, activity_type: str, content: str) -> LeadActivity:
    activity = LeadActivity(
        lead_id=lead_id,
        activity_type=activity_type,
        content=content,
        created_at=utcnow(),
    )
    db.add(activity)
    return activity


@router.get("/meta")
def get_leads_meta(db: Session = Depends(get_db)):
    """Return filter options and stage counts for the Lead Management UI."""
    sources = [r[0] for r in db.query(Lead.source).distinct().order_by(Lead.source).all() if r[0]]
    cities = [r[0] for r in db.query(Lead.city).distinct().order_by(Lead.city).all() if r[0]]
    stage_rows = db.query(Lead.stage, func.count(Lead.id)).group_by(Lead.stage).all()
    stage_counts = {stage: 0 for stage in VALID_STAGES}
    for stage, cnt in stage_rows:
        stage_counts[stage] = cnt

    return {
        "stages": VALID_STAGES,
        "urgencies": VALID_URGENCIES,
        "verticals": VALID_VERTICALS,
        "score_tiers": ["Hot", "Warm", "Cold"],
        "sources": sources,
        "cities": cities,
        "stage_counts": stage_counts,
    }


@router.get("", response_model=LeadListResponse)
def list_leads(
    search: str | None = Query(default=None, description="Search name, email, phone, city, or need"),
    stage: str | None = Query(default=None),
    source: str | None = Query(default=None),
    score_tier: str | None = Query(default=None),
    business_vertical: str | None = Query(default=None),
    min_score: int | None = Query(default=None, ge=0, le=100),
    max_score: int | None = Query(default=None, ge=0, le=100),
    limit: int = Query(default=250, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(Lead)

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Lead.name.ilike(pattern),
                Lead.email.ilike(pattern),
                Lead.phone.ilike(pattern),
                Lead.city.ilike(pattern),
                Lead.company.ilike(pattern),
                Lead.need.ilike(pattern),
            )
        )
    if stage:
        query = query.filter(Lead.stage == stage)
    if source:
        query = query.filter(Lead.source == source)
    if score_tier:
        query = query.filter(Lead.score_tier == score_tier)
    if business_vertical:
        query = query.filter(Lead.business_vertical == business_vertical)
    if min_score is not None:
        query = query.filter(Lead.final_score >= min_score)
    if max_score is not None:
        query = query.filter(Lead.final_score <= max_score)

    total = query.count()
    items = (
        query.order_by(Lead.updated_at.desc(), Lead.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return LeadListResponse(total=total, items=items)


@router.post("", response_model=LeadDetailOut, status_code=status.HTTP_201_CREATED)
def create_lead(payload: LeadCreate, db: Session = Depends(get_db)):
    cleaned_email = normalize_email(payload.email)
    if not payload.allow_duplicate:
        dup, reason = find_duplicate_lead(db, cleaned_email, payload.phone)
        if dup:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=reason,
            )

    lead = Lead(
        name=payload.name.strip(),
        email=cleaned_email,
        phone=payload.phone.strip() if payload.phone else None,
        company=payload.company.strip() if payload.company else None,
        city=payload.city.strip() if payload.city else None,
        business_vertical=payload.business_vertical,
        source=payload.source.strip() or "Website",
        stage=payload.stage,
        budget=payload.budget,
        need=payload.need.strip() if payload.need else None,
        urgency=payload.urgency,
        raw_message=payload.raw_message.strip() if payload.raw_message else None,
        email_opens=payload.email_opens,
        site_visits=payload.site_visits,
        replies_count=payload.replies_count,
        response_time_hours=payload.response_time_hours,
    )
    apply_baseline_score(lead)
    db.add(lead)
    db.flush()

    log_activity(db, lead.id, "created", f"Lead created via {lead.source} in stage '{lead.stage}'.")
    db.commit()
    db.refresh(lead)
    return lead


@router.get("/{lead_id}", response_model=LeadDetailOut)
def get_lead(lead_id: int, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Lead #{lead_id} not found.")
    return lead


@router.put("/{lead_id}", response_model=LeadDetailOut)
def update_lead(lead_id: int, payload: LeadUpdate, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Lead #{lead_id} not found.")

    updates = payload.model_dump(exclude_unset=True)
    if "email" in updates:
        updates["email"] = normalize_email(updates["email"])

    # Check duplicate only if email or phone is being changed
    new_email = updates.get("email", lead.email)
    new_phone = updates.get("phone", lead.phone)
    if ("email" in updates or "phone" in updates) and (new_email or new_phone):
        dup, reason = find_duplicate_lead(db, new_email, new_phone, exclude_lead_id=lead.id)
        if dup:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=reason)

    old_stage = lead.stage
    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip() or None if field in ("email", "phone", "company", "city", "need", "raw_message") else value.strip()
        setattr(lead, field, value)

    lead.updated_at = utcnow()
    apply_baseline_score(lead)

    if "stage" in updates and updates["stage"] != old_stage:
        if lead.stage == "Contacted":
            lead.last_contacted_at = utcnow()
        log_activity(db, lead.id, "stage_change", f"Stage moved from '{old_stage}' to '{lead.stage}'.")
    else:
        log_activity(db, lead.id, "note", "Lead details updated.")

    db.commit()
    db.refresh(lead)
    return lead


@router.patch("/{lead_id}/stage", response_model=LeadDetailOut)
def update_lead_stage(lead_id: int, payload: LeadStageUpdate, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Lead #{lead_id} not found.")

    old_stage = lead.stage
    lead.stage = payload.stage
    lead.updated_at = utcnow()
    if payload.stage == "Contacted" and not lead.last_contacted_at:
        lead.last_contacted_at = utcnow()

    msg = f"Stage moved from '{old_stage}' to '{payload.stage}'."
    if payload.note and payload.note.strip():
        msg = f"{msg} Note: {payload.note.strip()}"
    log_activity(db, lead.id, "stage_change", msg)

    db.commit()
    db.refresh(lead)
    return lead


@router.delete("/{lead_id}")
def delete_lead(lead_id: int, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Lead #{lead_id} not found.")

    name = lead.name
    db.delete(lead)
    db.commit()
    return {"deleted": True, "lead_id": lead_id, "message": f"Deleted lead #{lead_id} ({name})."}


@router.get("/{lead_id}/activities", response_model=list[LeadActivityOut])
def list_lead_activities(lead_id: int, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Lead #{lead_id} not found.")
    return (
        db.query(LeadActivity)
        .filter(LeadActivity.lead_id == lead_id)
        .order_by(LeadActivity.created_at.desc(), LeadActivity.id.desc())
        .all()
    )


@router.post("/{lead_id}/activities", response_model=LeadActivityOut, status_code=status.HTTP_201_CREATED)
def add_lead_activity(lead_id: int, payload: LeadActivityCreate, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Lead #{lead_id} not found.")

    activity = log_activity(db, lead.id, payload.activity_type, payload.content.strip())
    if payload.activity_type in ("call", "whatsapp", "email", "meeting"):
        lead.last_contacted_at = utcnow()
    lead.updated_at = utcnow()
    db.commit()
    db.refresh(activity)
    return activity


@router.post("/extract-and-create", response_model=MessageExtractResponse)
def extract_and_create_lead(payload: MessageExtractRequest, db: Session = Depends(get_db)):
    """Extract name, phone, budget, need, urgency from a raw WhatsApp/email message and auto-create lead."""
    extracted, mode = extract_lead_from_message(payload.raw_message, default_source=payload.source)

    dup, dup_reason = find_duplicate_lead(db, extracted.get("email"), extracted.get("phone"))
    if dup and not payload.allow_duplicate:
        return MessageExtractResponse(
            extracted=extracted,
            extraction_mode=mode,
            created=False,
            duplicate_found=True,
            duplicate_lead_id=dup.id,
            message=f"Extracted successfully, but skipped auto-create: {dup_reason}",
            lead=dup,
        )

    if not payload.auto_create:
        return MessageExtractResponse(
            extracted=extracted,
            extraction_mode=mode,
            created=False,
            duplicate_found=bool(dup),
            duplicate_lead_id=dup.id if dup else None,
            message="Message extracted for preview (auto_create=False).",
            lead=None,
        )

    lead = Lead(
        name=extracted["name"],
        email=normalize_email(extracted.get("email")),
        phone=extracted.get("phone"),
        city=extracted.get("city"),
        business_vertical=extracted["business_vertical"],
        source=payload.source.strip() or "WhatsApp",
        stage="New",
        budget=float(extracted.get("budget") or 0.0),
        need=extracted.get("need"),
        urgency=extracted["urgency"],
        raw_message=payload.raw_message.strip(),
    )
    apply_baseline_score(lead)
    db.add(lead)
    db.flush()

    log_activity(
        db,
        lead.id,
        "created",
        f"Auto-created from pasted {lead.source} message via {mode}.",
    )
    db.commit()
    db.refresh(lead)

    return MessageExtractResponse(
        extracted=extracted,
        extraction_mode=mode,
        created=True,
        duplicate_found=False,
        duplicate_lead_id=None,
        message=f"Lead #{lead.id} ({lead.name}) extracted and created successfully!",
        lead=lead,
    )


def _pick_col(row: dict[str, str], aliases: list[str]) -> str:
    for alias in aliases:
        if alias in row and row[alias] is not None and str(row[alias]).strip():
            return str(row[alias]).strip()
    return ""


def _parse_float_budget(val: str) -> float:
    if not val:
        return 0.0
    cleaned = re.sub(r"[₹,\s]", "", val.lower())
    try:
        if cleaned.endswith("cr"):
            return float(cleaned[:-2]) * 1_00_00_000
        if cleaned.endswith("l") or cleaned.endswith("lakh") or cleaned.endswith("lakhs"):
            num = re.sub(r"[^\d.]", "", cleaned)
            return float(num) * 1_00_000 if num else 0.0
        return max(0.0, float(re.sub(r"[^\d.]", "", cleaned) or 0.0))
    except ValueError:
        return 0.0


MAX_CSV_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB safety limit


@router.post("/import-csv", response_model=CSVImportResponse)
async def import_leads_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Bulk import leads from CSV with duplicate detection by email and phone."""
    safe_name = Path(file.filename or "").name
    if not safe_name or not safe_name.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload a valid .csv file.",
        )

    raw_bytes = await file.read()
    if len(raw_bytes) > MAX_CSV_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="CSV file exceeds the 5 MB security upload limit.",
        )
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw_bytes.decode("latin-1", errors="replace")

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV file appears to be empty or missing a header row.",
        )

    # Pre-load existing normalized emails & phones for O(1) duplicate checks
    existing_emails: dict[str, int] = {}
    existing_phones: dict[str, int] = {}
    for lid, em, ph in db.query(Lead.id, Lead.email, Lead.phone).all():
        ne = normalize_email(em)
        np = normalize_phone_digits(ph)
        if ne:
            existing_emails[ne] = lid
        if np:
            existing_phones[np] = lid

    created_ids: list[int] = []
    duplicates: list[CSVImportDuplicate] = []
    errors: list[CSVImportError] = []
    total_rows = 0

    for row_idx, raw_row in enumerate(reader, start=2):
        total_rows += 1
        row = {(k or "").strip().lower(): (v or "").strip() for k, v in raw_row.items()}

        name = _pick_col(row, ["name", "full_name", "lead_name", "customer_name"])
        if not name:
            errors.append(CSVImportError(row=row_idx, reason="Missing required 'name' column value."))
            continue

        email = normalize_email(_pick_col(row, ["email", "email_id", "mail"]))
        phone = _pick_col(row, ["phone", "mobile", "phone_number", "whatsapp"]) or None
        norm_phone = normalize_phone_digits(phone)

        if email and email in existing_emails:
            duplicates.append(
                CSVImportDuplicate(
                    row=row_idx,
                    name=name,
                    reason=f"Duplicate email '{email}' (matches Lead #{existing_emails[email]})",
                )
            )
            continue

        if norm_phone and norm_phone in existing_phones:
            duplicates.append(
                CSVImportDuplicate(
                    row=row_idx,
                    name=name,
                    reason=f"Duplicate phone '{phone}' (matches Lead #{existing_phones[norm_phone]})",
                )
            )
            continue

        vertical_raw = _pick_col(row, ["business_vertical", "vertical", "industry"])
        vertical = "Coaching Institute" if "coach" in vertical_raw.lower() else "Real Estate"

        stage_raw = _pick_col(row, ["stage", "status"]).title()
        stage = stage_raw if stage_raw in VALID_STAGES else "New"

        urgency_raw = _pick_col(row, ["urgency", "priority"]).title()
        urgency = urgency_raw if urgency_raw in VALID_URGENCIES else "Medium"

        source = _pick_col(row, ["source", "lead_source", "channel"]) or "CSV"
        budget = _parse_float_budget(_pick_col(row, ["budget", "budget_inr", "amount"]))
        need = _pick_col(row, ["need", "requirement", "interest", "course", "property"]) or None
        city = _pick_col(row, ["city", "location"]) or None
        company = _pick_col(row, ["company", "profile", "organization"]) or None

        lead = Lead(
            name=name,
            email=email,
            phone=phone,
            company=company,
            city=city,
            business_vertical=vertical,
            source=source,
            stage=stage,
            budget=budget,
            need=need,
            urgency=urgency,
        )
        apply_baseline_score(lead)
        db.add(lead)
        db.flush()

        log_activity(db, lead.id, "created", f"Imported via CSV ({file.filename}).")
        created_ids.append(lead.id)

        # Also prevent duplicates within the same CSV file
        if email:
            existing_emails[email] = lead.id
        if norm_phone:
            existing_phones[norm_phone] = lead.id

    db.commit()

    return CSVImportResponse(
        total_rows=total_rows,
        created_count=len(created_ids),
        skipped_duplicates_count=len(duplicates),
        error_count=len(errors),
        created_ids=created_ids,
        duplicates=duplicates,
        errors=errors,
    )
