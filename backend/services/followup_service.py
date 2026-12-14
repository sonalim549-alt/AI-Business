"""Module 3: Automated Follow-up Assistant Service.

Handles:
1. Personalized LLM follow-up drafting (Email/WhatsApp, tone, English/Hindi/Hinglish) + robust fallback templates
2. Score-based multi-step sequence generation (Hot / Warm / Cold)
3. Human-in-the-loop approval & sending (SMTP Email, Twilio WhatsApp sandbox, or Simulated Demo Mode)
4. APScheduler 3-day no-reply reminder job & simulated lead reply helper
"""

from __future__ import annotations

import re
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Any

import requests
from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import SessionLocal
from backend.models import FollowUpMessage, Lead, LeadActivity
from backend.services.llm_service import generate_json, is_demo_mode
from backend.services.scoring_service import score_lead_instance

SEQUENCE_PLANS: dict[str, list[tuple[int, str, timedelta]]] = {
    "Hot": [
        (1, "Hot • Step 1 (Within 1 hour)", timedelta(hours=1)),
        (2, "Hot • Step 2 (Day 1)", timedelta(days=1)),
        (3, "Hot • Step 3 (Day 3)", timedelta(days=3)),
    ],
    "Warm": [
        (1, "Warm • Step 1 (Day 1)", timedelta(days=1)),
        (2, "Warm • Step 2 (Day 4)", timedelta(days=4)),
        (3, "Warm • Step 3 (Day 7)", timedelta(days=7)),
    ],
    "Cold": [
        (1, "Cold • Step 1 (Day 3)", timedelta(days=3)),
        (2, "Cold • Step 2 (Day 10)", timedelta(days=10)),
    ],
}

_scheduler: BackgroundScheduler | None = None
_last_scan_at: datetime | None = None
_last_flagged_count: int = 0


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def format_inr(amount: float) -> str:
    if amount >= 1_00_00_000:
        return f"₹{amount / 1_00_00_000:.2f} Cr"
    if amount >= 1_00_000:
        return f"₹{amount / 1_00_000:.1f} Lakh"
    if amount > 0:
        return f"₹{amount:,.0f}"
    return "your preferred budget"


def _build_fallback_message(
    lead: Lead,
    channel: str,
    tone: str,
    language: str,
    step_label: str | None = None,
    recent_notes: list[str] | None = None,
) -> dict[str, str | None]:
    """Guaranteed high-quality template fallback so the demo never breaks on LLM/API failure."""
    name = lead.name.split()[0] if lead.name else "there"
    need = lead.need or ("your property search" if lead.business_vertical == "Real Estate" else "your coaching batch inquiry")
    budget_txt = format_inr(lead.budget)
    city_txt = f" in {lead.city}" if lead.city else ""
    cta = (
        "a quick site visit or virtual floor-plan walkthrough"
        if lead.business_vertical == "Real Estate"
        else "a free demo class and scholarship counseling session"
    )
    note_hint = f" Following up on our last note ({recent_notes[0][:80]})." if recent_notes else ""

    if language == "Hindi":
        if tone == "urgent":
            body = (
                f"नमस्ते {name} जी, {need}{city_txt} (बजट लगभग {budget_txt}) के लिए अभी सीमित स्लॉट उपलब्ध हैं। "
                f"क्या हम आज या कल {cta} शेड्यूल कर सकते हैं? कृपया 'हाँ' लिखकर रिप्लाई करें।"
            )
            subject = f"तत्काल अपडेट: {need} के लिए विशेष स्लॉट"
        elif tone == "professional":
            body = (
                f"नमस्ते {name} जी, आशा है आप स्वस्थ होंगे। {need}{city_txt} ({budget_txt}) के संबंध में आपकी रुचि के लिए धन्यवाद। "
                f"हम आपके लिए {cta} व्यवस्थित करना चाहेंगे। कृपया अपना सुविधाजनक समय साझा करें।"
            )
            subject = f"{need} के संबंध में जानकारी एवं अगला कदम"
        else:
            body = (
                f"नमस्ते {name} जी! {need}{city_txt} ({budget_txt}) के बारे में एक छोटा सा फॉलो-अप। "
                f"क्या आप इस हफ्ते {cta} के लिए समय निकाल पाएंगे? मैं आपकी हर जानकारी में मदद के लिए तैयार हूँ।"
            )
            subject = f"{name} जी, {need} के लिए अगला कदम"
    elif language == "Hinglish":
        if tone == "urgent":
            body = (
                f"Namaste {name} ji! {need}{city_txt} (budget approx {budget_txt}) ke liye best options/seats fast fill ho rahe hain.{note_hint} "
                f"Kya hum aaj ya kal {cta} lock karein? Reply 'YES' aur main slot confirm kar deta hoon!"
            )
            subject = f"Priority Slot: {need} ({budget_txt})"
        elif tone == "professional":
            body = (
                f"Namaste {name} ji, umeed hai aap achhe honge. Aapki {need}{city_txt} ({budget_txt}) enquiry ke regarding follow-up kar rahe hain.{note_hint} "
                f"Hum aapke liye {cta} arrange karna chahenge. Aapka suitable time bataiye."
            )
            subject = f"Follow-up regarding {need}"
        else:
            body = (
                f"Hi {name} ji! Bas ek quick follow-up aapki {need}{city_txt} ({budget_txt}) enquiry ke liye.{note_hint} "
                f"Is weekend {cta} plan karein? Koi bhi doubt ho toh seedha reply kar dijiye!"
            )
            subject = f"Quick check-in: {need}"
    else:  # English
        if tone == "urgent":
            body = (
                f"Hi {name}, quick priority update on {need}{city_txt} (budget around {budget_txt}) — "
                f"availability is moving fast this week.{note_hint} "
                f"Can we lock in {cta} today or tomorrow? Reply with a time that works and I'll confirm right away."
            )
            subject = f"Priority availability for {need}"
        elif tone == "professional":
            body = (
                f"Dear {name},\n\nThank you for your interest in {need}{city_txt} within {budget_txt}.{note_hint} "
                f"Based on your current stage ({lead.stage}), I would be glad to arrange {cta} and share transparent pricing details. "
                f"Please let me know your preferred time slot.\n\nBest regards,\nGrowthPulse Advisory Team"
            )
            subject = f"Next steps for {need} ({budget_txt})"
        else:
            body = (
                f"Hi {name}! Hope you're doing great. Checking in regarding {need}{city_txt} (around {budget_txt}).{note_hint} "
                f"Would you like to book {cta} this week? Happy to share brochure details or answer any quick questions!"
            )
            subject = f"Quick follow-up on {need}"

    if step_label and channel == "WhatsApp" and "Step 2" in step_label:
        body = f"{body} (Sharing updated brochure/schedule on request.)"
    elif step_label and channel == "WhatsApp" and "Step 3" in step_label:
        body = f"{body} (Let us know if you'd prefer a later date.)"

    return {
        "subject": subject if channel == "Email" else None,
        "message_body": body,
    }


def generate_personalized_draft(
    db: Session,
    lead: Lead,
    channel: str = "WhatsApp",
    tone: str = "friendly",
    language: str = "English",
    step_label: str | None = None,
    custom_context: str | None = None,
) -> tuple[str | None, str, str]:
    """Use LLM (with guaranteed fallback template) to draft a personalized follow-up."""
    recent_activities = (
        db.query(LeadActivity)
        .filter(LeadActivity.lead_id == lead.id)
        .order_by(LeadActivity.created_at.desc())
        .limit(5)
        .all()
    )
    notes_list = [f"[{a.activity_type}] {a.content}" for a in recent_activities]

    system_prompt = (
        "You are an expert Indian SMB sales assistant (Real Estate & Coaching Institutes). "
        "Draft a concise, warm, high-converting follow-up message strictly as JSON with keys: "
        "'subject' (string for Email, null for WhatsApp) and 'message_body' (string). "
        "Match the requested tone (friendly, professional, or urgent) and language "
        "(English, Hindi in Devanagari script, or Hinglish in natural Romanized Hindi+English). "
        "For WhatsApp keep it under 65 words; for Email keep it crisp under 120 words."
    )

    prompt = (
        f"Channel: {channel}\n"
        f"Tone: {tone}\n"
        f"Language: {language}\n"
        f"Lead Name: {lead.name}\n"
        f"Business Vertical: {lead.business_vertical}\n"
        f"City: {lead.city or 'India'}\n"
        f"Need: {lead.need or 'General inquiry'}\n"
        f"Budget: {format_inr(lead.budget)}\n"
        f"Stage: {lead.stage}\n"
        f"Score: {lead.final_score}/100 ({lead.score_tier}) — {lead.score_reason or ''}\n"
        f"Sequence Context: {step_label or 'Single personalized follow-up'}\n"
        f"Past Notes: {'; '.join(notes_list) if notes_list else 'None yet'}\n"
        f"Extra Instructions: {custom_context or 'Include a clear, low-friction call to action.'}"
    )

    fallback_data = _build_fallback_message(
        lead=lead,
        channel=channel,
        tone=tone,
        language=language,
        step_label=step_label,
        recent_notes=[a.content for a in recent_activities],
    )

    data, mode = generate_json(
        prompt=prompt,
        system_prompt=system_prompt,
        fallback_fn=lambda: fallback_data,
    )

    body = str(data.get("message_body") or fallback_data["message_body"]).strip()
    subject = None
    if channel == "Email":
        subject = str(data.get("subject") or fallback_data["subject"] or f"Follow-up: {lead.need or lead.name}").strip()

    gen_mode = "fallback_template" if mode == "heuristic_fallback" else mode
    return subject, body, gen_mode


def create_single_draft(
    db: Session,
    lead: Lead,
    channel: str,
    tone: str,
    language: str,
    custom_context: str | None = None,
) -> FollowUpMessage:
    subject, body, gen_mode = generate_personalized_draft(
        db=db,
        lead=lead,
        channel=channel,
        tone=tone,
        language=language,
        custom_context=custom_context,
    )
    fu = FollowUpMessage(
        lead_id=lead.id,
        channel=channel,
        subject=subject,
        message_body=body,
        status="Pending",
        tone=tone,
        language=language,
        sequence_step=1,
        sequence_label=f"{lead.score_tier} • Custom Draft",
        generation_mode=gen_mode,
        lead_stage_snapshot=lead.stage,
        lead_score_snapshot=lead.final_score,
        due_at=utcnow(),
    )
    db.add(fu)
    db.commit()
    db.refresh(fu)
    return fu


def create_sequence_for_lead(
    db: Session,
    lead: Lead,
    channel: str = "WhatsApp",
    tone: str = "friendly",
    language: str = "English",
    replace_pending: bool = True,
) -> list[FollowUpMessage]:
    """Auto-create score-tiered sequence (Hot: 1h/D1/D3, Warm: D1/D4/D7, Cold: D3/D10)."""
    if replace_pending:
        (
            db.query(FollowUpMessage)
            .filter(FollowUpMessage.lead_id == lead.id, FollowUpMessage.status == "Pending")
            .update({"status": "Skipped", "delivery_note": "Replaced by newly generated sequence"})
        )

    plan = SEQUENCE_PLANS.get(lead.score_tier, SEQUENCE_PLANS["Warm"])
    now = utcnow()
    created: list[FollowUpMessage] = []

    for step_num, label, delta in plan:
        subject, body, gen_mode = generate_personalized_draft(
            db=db,
            lead=lead,
            channel=channel,
            tone=tone,
            language=language,
            step_label=label,
        )
        fu = FollowUpMessage(
            lead_id=lead.id,
            channel=channel,
            subject=subject,
            message_body=body,
            status="Pending",
            tone=tone,
            language=language,
            sequence_step=step_num,
            sequence_label=label,
            generation_mode=gen_mode,
            lead_stage_snapshot=lead.stage,
            lead_score_snapshot=lead.final_score,
            due_at=now + delta,
        )
        db.add(fu)
        created.append(fu)

    db.add(
        LeadActivity(
            lead_id=lead.id,
            activity_type="note",
            content=(
                f"Auto-created {lead.score_tier} follow-up sequence ({len(created)} steps, "
                f"{channel}, {tone}, {language}) awaiting approval."
            ),
            created_at=now,
        )
    )
    db.commit()
    for item in created:
        db.refresh(item)
    return created


def _send_via_smtp(to_email: str, subject: str, body: str) -> tuple[bool, str]:
    settings = get_settings()
    if not (settings.smtp_user and settings.smtp_password):
        return False, "SMTP credentials not configured in .env; fell back to Simulated send."
    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = settings.smtp_from or settings.smtp_user
        msg["To"] = to_email
        msg.set_content(body)
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=12) as server:
            server.starttls()
            server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)
        return True, f"Sent live via SMTP ({settings.smtp_host}) to {to_email}."
    except Exception as exc:
        return False, f"SMTP error ({exc}); logged via Simulated send."


def _format_whatsapp_e164(phone: str) -> str:
    digits = re.sub(r"\D", "", phone)
    if len(digits) == 10:
        return f"whatsapp:+91{digits}"
    if digits.startswith("91") and len(digits) == 12:
        return f"whatsapp:+{digits}"
    return f"whatsapp:+{digits}"


def _send_via_twilio_whatsapp(to_phone: str, body: str) -> tuple[bool, str]:
    settings = get_settings()
    if not (settings.twilio_account_sid and settings.twilio_auth_token):
        return False, "Twilio sandbox credentials not configured in .env; fell back to Simulated send."
    try:
        url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.twilio_account_sid}/Messages.json"
        to_addr = _format_whatsapp_e164(to_phone)
        resp = requests.post(
            url,
            data={
                "From": settings.twilio_whatsapp_from,
                "To": to_addr,
                "Body": body,
            },
            auth=(settings.twilio_account_sid, settings.twilio_auth_token),
            timeout=12,
        )
        if resp.ok:
            sid = resp.json().get("sid", "")
            return True, f"Sent live via Twilio WhatsApp Sandbox to {to_addr} (SID: {sid})."
        return False, f"Twilio returned {resp.status_code}; logged via Simulated send."
    except Exception as exc:
        return False, f"Twilio error ({exc}); logged via Simulated send."


def approve_and_optionally_send(
    db: Session,
    fu: FollowUpMessage,
    send_now: bool = True,
    demo_mode: bool = True,
) -> FollowUpMessage:
    """Human-in-the-loop approval; nothing is ever sent without explicit approval."""
    now = utcnow()
    lead = db.query(Lead).filter(Lead.id == fu.lead_id).first()
    if not lead:
        raise ValueError(f"Associated lead #{fu.lead_id} not found.")

    fu.status = "Approved"
    fu.approved_at = now

    if not send_now:
        db.commit()
        db.refresh(fu)
        return fu

    # Attempt real send only if demo_mode is False
    if demo_mode:
        delivery_mode = "simulated"
        target = lead.email if fu.channel == "Email" else (lead.phone or "WhatsApp")
        delivery_note = f"Simulated {fu.channel} send to {target} (Demo Mode ON)."
    elif fu.channel == "Email":
        if not lead.email:
            delivery_mode = "simulated"
            delivery_note = "Lead has no email address; logged as Simulated send."
        else:
            ok, note = _send_via_smtp(lead.email, fu.subject or "Follow-up", fu.message_body)
            delivery_mode = "smtp" if ok else "simulated"
            delivery_note = note
    else:  # WhatsApp
        if not lead.phone:
            delivery_mode = "simulated"
            delivery_note = "Lead has no phone number; logged as Simulated send."
        else:
            ok, note = _send_via_twilio_whatsapp(lead.phone, fu.message_body)
            delivery_mode = "twilio" if ok else "simulated"
            delivery_note = note

    fu.status = "Sent"
    fu.sent_at = now
    fu.delivery_mode = delivery_mode
    fu.delivery_note = delivery_note

    # Log in lead activity timeline
    act_type = "email" if fu.channel == "Email" else "whatsapp"
    preview = fu.message_body[:140] + ("..." if len(fu.message_body) > 140 else "")
    db.add(
        LeadActivity(
            lead_id=lead.id,
            activity_type=act_type,
            content=f"Sent approved {fu.channel} follow-up [{delivery_mode.upper()} | {fu.tone}/{fu.language}]: \"{preview}\"",
            created_at=now,
        )
    )

    # Update last_contacted_at and move stage New -> Contacted on first send
    lead.last_contacted_at = now
    lead.updated_at = now
    if lead.stage == "New":
        lead.stage = "Contacted"
        db.add(
            LeadActivity(
                lead_id=lead.id,
                activity_type="stage_change",
                content="Stage auto-moved from 'New' to 'Contacted' after first approved follow-up send.",
                created_at=now,
            )
        )

    db.commit()
    db.refresh(fu)
    return fu


def scan_and_flag_no_reply_leads(db: Session | None = None, days_threshold: int = 3) -> dict[str, Any]:
    """APScheduler job: flag active leads with no reply for >= 3 days."""
    global _last_scan_at, _last_flagged_count
    owns_session = db is None
    session = db or SessionLocal()
    try:
        now = utcnow()
        cutoff = now - timedelta(days=days_threshold)
        leads = session.query(Lead).all()
        flagged = 0

        for lead in leads:
            if lead.stage in ("Won", "Lost"):
                lead.needs_attention = False
                lead.attention_reason = None
                continue

            needs_flag = False
            reason = None

            if lead.last_contacted_at is not None:
                no_reply_since_contact = (
                    lead.last_replied_at is None or lead.last_replied_at < lead.last_contacted_at
                )
                if no_reply_since_contact and lead.last_contacted_at <= cutoff:
                    days = max(days_threshold, (now - lead.last_contacted_at).days)
                    needs_flag = True
                    reason = f"No reply for {days} days since last contact"
            elif lead.stage == "New" and lead.created_at <= cutoff:
                days = max(days_threshold, (now - lead.created_at).days)
                needs_flag = True
                reason = f"Untouched New lead for {days} days"

            lead.needs_attention = needs_flag
            lead.attention_reason = reason
            if needs_flag:
                flagged += 1

        session.commit()
        _last_scan_at = now
        _last_flagged_count = flagged
        return {
            "scanned_at": now.isoformat(),
            "days_threshold": days_threshold,
            "flagged_count": flagged,
        }
    finally:
        if owns_session:
            session.close()


def simulate_lead_reply(
    db: Session,
    lead: Lead,
    channel: str = "WhatsApp",
    reply_text: str = "Thanks for following up! Let's connect this weekend.",
) -> Lead:
    """Demo helper: simulate an incoming lead reply, clear 3-day alert, log activity & rescore."""
    now = utcnow()
    lead.last_replied_at = now
    lead.replies_count = int(lead.replies_count or 0) + 1
    if lead.last_contacted_at:
        hrs = max(0.2, round((now - lead.last_contacted_at).total_seconds() / 3600.0, 1))
        if lead.response_time_hours is None or hrs < lead.response_time_hours:
            lead.response_time_hours = min(hrs, 48.0)
    elif lead.response_time_hours is None:
        lead.response_time_hours = 1.5

    lead.needs_attention = False
    lead.attention_reason = None
    lead.updated_at = now

    act_type = "email" if channel == "Email" else "whatsapp"
    db.add(
        LeadActivity(
            lead_id=lead.id,
            activity_type=act_type,
            content=f"Simulated lead reply received ({channel}): \"{reply_text.strip()}\"",
            created_at=now,
        )
    )
    score_lead_instance(lead)
    db.commit()
    db.refresh(lead)
    return lead


def start_followup_scheduler() -> None:
    """Start APScheduler background job checking 3-day no-reply reminders."""
    global _scheduler
    if _scheduler and _scheduler.running:
        return
    # Run an immediate initial scan so Needs Attention is populated on startup
    scan_and_flag_no_reply_leads()
    _scheduler = BackgroundScheduler(daemon=True)
    _scheduler.add_job(
        scan_and_flag_no_reply_leads,
        trigger="interval",
        minutes=15,
        id="no_reply_3day_reminder_scan",
        replace_existing=True,
    )
    _scheduler.start()


def stop_followup_scheduler() -> None:
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
    _scheduler = None


def get_scheduler_status() -> dict[str, Any]:
    settings = get_settings()
    return {
        "scheduler_running": bool(_scheduler and _scheduler.running),
        "interval_minutes": 15,
        "last_scan_at": _last_scan_at.isoformat() if _last_scan_at else None,
        "last_flagged_count": _last_flagged_count,
        "default_demo_mode": is_demo_mode(),
        "smtp_configured": bool(settings.smtp_user and settings.smtp_password),
        "twilio_configured": bool(settings.twilio_account_sid and settings.twilio_auth_token),
    }
