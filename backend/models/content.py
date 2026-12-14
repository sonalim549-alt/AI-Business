from datetime import date, datetime, timezone
from sqlalchemy import JSON, Date, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class BusinessProfile(Base):
    __tablename__ = "business_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    business_name: Mapped[str] = mapped_column(String(200), nullable=False)
    industry: Mapped[str] = mapped_column(String(100), nullable=False, default="Real Estate")
    target_audience: Mapped[str] = mapped_column(Text, nullable=False)
    brand_voice: Mapped[str] = mapped_column(String(250), nullable=False)
    products_services: Mapped[str] = mapped_column(Text, nullable=False)
    city: Mapped[str] = mapped_column(String(120), nullable=False, default="Pune")
    languages: Mapped[list] = mapped_column(JSON, nullable=False, default=lambda: ["English", "Hinglish", "Hindi"])
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_docs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    filename: Mapped[str] = mapped_column(String(250), nullable=False)
    file_type: Mapped[str] = mapped_column(String(20), nullable=False, default="txt")
    chunk_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    char_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    preview_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class BlogContent(Base):
    __tablename__ = "blog_contents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    topic: Mapped[str] = mapped_column(String(250), nullable=False)
    content_type: Mapped[str] = mapped_column(String(60), nullable=False, default="Blog Post")
    tone: Mapped[str] = mapped_column(String(40), nullable=False, default="Professional")
    language: Mapped[str] = mapped_column(String(30), nullable=False, default="English")
    brand_voice: Mapped[str] = mapped_column(String(200), nullable=False, default="Professional & Helpful")
    target_audience: Mapped[str | None] = mapped_column(String(250), nullable=True)
    seo_keywords: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    outline: Mapped[str] = mapped_column(Text, nullable=False)
    draft: Mapped[str] = mapped_column(Text, nullable=False)
    meta_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    meta_description: Mapped[str | None] = mapped_column(String(320), nullable=True)
    channel_rewrites: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    rag_sources: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    generation_mode: Mapped[str | None] = mapped_column(String(60), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class SocialPost(Base):
    __tablename__ = "social_posts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    plan_name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    day_number: Mapped[int] = mapped_column(Integer, nullable=False)
    scheduled_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    platform: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    post_idea: Mapped[str | None] = mapped_column(String(250), nullable=True)
    content_pillar: Mapped[str] = mapped_column(String(100), nullable=False)
    caption: Mapped[str] = mapped_column(Text, nullable=False)
    hashtags: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    best_posting_time: Mapped[str] = mapped_column(String(40), nullable=False)
    image_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="Planned"
    )  # Planned | Posted
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
