from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class FollowUpMessage(Base):
    __tablename__ = "followups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    lead_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True
    )
    channel: Mapped[str] = mapped_column(
        String(20), nullable=False, default="WhatsApp"
    )  # Email | WhatsApp
    subject: Mapped[str | None] = mapped_column(String(200), nullable=True)
    message_body: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="Pending", index=True
    )  # Pending | Approved | Sent | Skipped

    tone: Mapped[str] = mapped_column(String(30), nullable=False, default="friendly")
    language: Mapped[str] = mapped_column(String(30), nullable=False, default="English")
    sequence_step: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    sequence_label: Mapped[str | None] = mapped_column(String(100), nullable=True)

    delivery_mode: Mapped[str | None] = mapped_column(String(40), nullable=True)
    delivery_note: Mapped[str | None] = mapped_column(String(250), nullable=True)
    generation_mode: Mapped[str | None] = mapped_column(String(60), nullable=True)

    lead_stage_snapshot: Mapped[str | None] = mapped_column(String(30), nullable=True)
    lead_score_snapshot: Mapped[int | None] = mapped_column(Integer, nullable=True)

    due_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    lead = relationship("Lead", back_populates="followups")
