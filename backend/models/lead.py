from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Lead(Base):
    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    email: Mapped[str | None] = mapped_column(String(200), nullable=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    company: Mapped[str | None] = mapped_column(String(150), nullable=True)
    city: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    business_vertical: Mapped[str] = mapped_column(
        String(50), nullable=False, default="Real Estate", index=True
    )  # Real Estate | Coaching Institute

    source: Mapped[str] = mapped_column(String(50), nullable=False, default="Website", index=True)
    campaign_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True, index=True
    )
    stage: Mapped[str] = mapped_column(
        String(30), nullable=False, default="New", index=True
    )  # New | Contacted | Qualified | Won | Lost

    budget: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    need: Mapped[str | None] = mapped_column(Text, nullable=True)
    urgency: Mapped[str] = mapped_column(
        String(20), nullable=False, default="Medium"
    )  # Low | Medium | High
    raw_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Engagement & response metrics (used by rules + ML scoring; never leaks stage)
    email_opens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    site_visits: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    replies_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    response_time_hours: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Lead Scoring fields
    rules_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ml_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    final_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0, index=True)
    score_tier: Mapped[str] = mapped_column(
        String(20), nullable=False, default="Cold", index=True
    )  # Hot | Warm | Cold
    score_reason: Mapped[str | None] = mapped_column(String(300), nullable=True)

    # Follow-up tracking & 3-day no-reply reminder flag
    last_contacted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_replied_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    needs_attention: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    attention_reason: Mapped[str | None] = mapped_column(String(250), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )

    followups = relationship(
        "FollowUpMessage",
        back_populates="lead",
        cascade="all, delete-orphan",
    )
    activities = relationship(
        "LeadActivity",
        back_populates="lead",
        cascade="all, delete-orphan",
        order_by="LeadActivity.created_at.desc()",
    )


class LeadActivity(Base):
    __tablename__ = "lead_activities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    lead_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True
    )
    activity_type: Mapped[str] = mapped_column(
        String(40), nullable=False, default="note"
    )  # note | stage_change | created | call | whatsapp | email | meeting
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    lead = relationship("Lead", back_populates="activities")
