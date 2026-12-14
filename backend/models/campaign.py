from datetime import datetime, timezone
from sqlalchemy import JSON, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class MarketingCampaign(Base):
    __tablename__ = "campaigns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    product: Mapped[str] = mapped_column(String(200), nullable=False)
    goal: Mapped[str] = mapped_column(String(200), nullable=False)
    budget: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    duration: Mapped[str] = mapped_column(String(60), nullable=False, default="4 Weeks")
    target_audience: Mapped[str] = mapped_column(Text, nullable=False)

    target_segments: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    recommended_channels: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    core_messaging: Mapped[str] = mapped_column(Text, nullable=False)
    key_messages: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    ab_ad_copy: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    timeline: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    kpis_expected: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    generation_mode: Mapped[str | None] = mapped_column(String(60), nullable=True)

    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="Draft", index=True
    )  # Draft | Active | Completed
    simulated_impressions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    simulated_clicks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    simulated_conversions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
