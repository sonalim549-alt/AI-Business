from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ContentType = Literal["Blog Post", "Email Newsletter", "Landing Page Copy", "Ad Copy"]
LanguageType = Literal["English", "Hindi", "Hinglish"]
ContentActionType = Literal["generate", "regenerate", "shorten", "more_persuasive"]
SocialStatusType = Literal["Planned", "Posted"]


# --- Business Profile ---
class BusinessProfileIn(BaseModel):
    business_name: str = Field(..., min_length=2, max_length=200)
    industry: str = Field(..., min_length=2, max_length=100)
    target_audience: str = Field(..., min_length=3, max_length=1000)
    brand_voice: str = Field(..., min_length=3, max_length=250)
    products_services: str = Field(..., min_length=3, max_length=1500)
    city: str = Field(..., min_length=2, max_length=120)
    languages: list[str] = Field(default_factory=lambda: ["English", "Hinglish", "Hindi"])


class BusinessProfileOut(BusinessProfileIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    updated_at: datetime


# --- Module A: AI Content Marketing Assistant ---
class ChannelRewrites(BaseModel):
    linkedin: str = Field(..., min_length=10)
    instagram: str = Field(..., min_length=10)
    whatsapp: str = Field(..., min_length=10)


class ContentLLMOutput(BaseModel):
    seo_keywords: list[str] = Field(..., min_length=3)
    outline: list[str] = Field(..., min_length=3)
    full_draft: str = Field(..., min_length=40)
    meta_title: str = Field(..., min_length=10)
    meta_description: str = Field(..., min_length=20)
    channel_rewrites: ChannelRewrites


class ContentGenerateRequest(BaseModel):
    topic: str = Field(..., min_length=3, max_length=250)
    content_type: ContentType = "Blog Post"
    tone: str = Field(default="Professional", max_length=40)
    language: LanguageType = "English"
    use_rag: bool = True
    action: ContentActionType = "generate"
    existing_draft: str | None = None


class ContentSaveRequest(BaseModel):
    topic: str = Field(..., min_length=2, max_length=250)
    content_type: str = "Blog Post"
    tone: str = "Professional"
    language: str = "English"
    seo_keywords: list[str] = []
    outline: str
    draft: str
    meta_title: str | None = None
    meta_description: str | None = None
    channel_rewrites: dict = {}
    rag_sources: list[str] = []
    generation_mode: str | None = None


class ContentLibraryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    topic: str
    content_type: str
    tone: str
    language: str
    brand_voice: str
    target_audience: str | None
    seo_keywords: list[str]
    outline: str
    draft: str
    meta_title: str | None
    meta_description: str | None
    channel_rewrites: dict
    rag_sources: list[str]
    generation_mode: str | None
    created_at: datetime


# --- Module B: Social Media Content Planner ---
class SocialPostLLMItem(BaseModel):
    day_number: int = Field(..., ge=1, le=30)
    platform: str = Field(..., min_length=2)
    post_idea: str = Field(..., min_length=5)
    content_pillar: str = Field(..., min_length=2)
    caption: str = Field(..., min_length=10)
    hashtags: list[str] = Field(..., min_length=2)
    best_posting_time: str = Field(..., min_length=3)
    image_prompt: str = Field(..., min_length=8)


class SocialPlanLLMOutput(BaseModel):
    posts: list[SocialPostLLMItem] = Field(..., min_length=7)


class SocialPlanGenerateRequest(BaseModel):
    plan_name: str | None = Field(default=None, max_length=150)
    platforms: list[str] = Field(default_factory=lambda: ["Instagram", "LinkedIn", "Facebook", "WhatsApp"])
    posting_frequency: str = Field(default="Daily (30 posts)", max_length=60)
    goal: str = Field(default="Lead Generation & Demo/Site Visit Bookings", max_length=200)
    month: str = Field(default="January 2027", max_length=60)
    start_date: date | None = None
    festivals_events: str = Field(
        default="New Year, Makar Sankranti, Republic Day, Weekend Open House / Scholarship Drive",
        max_length=500,
    )


class SocialPostUpdateRequest(BaseModel):
    platform: str | None = None
    post_idea: str | None = None
    caption: str | None = None
    hashtags: list[str] | None = None
    best_posting_time: str | None = None
    image_prompt: str | None = None
    status: SocialStatusType | None = None


class SocialPostOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    plan_name: str
    day_number: int
    scheduled_date: date
    platform: str
    post_idea: str | None
    content_pillar: str
    caption: str
    hashtags: list[str]
    best_posting_time: str
    image_prompt: str | None
    status: str
    created_at: datetime


# --- Module C: AI Marketing Campaign Generator ---
class CampaignSegment(BaseModel):
    segment_name: str
    description: str
    hook_angle: str


class CampaignChannelSplit(BaseModel):
    channel: str
    budget_share_pct: int = Field(..., ge=1, le=100)
    amount_inr: float = Field(..., ge=0)
    rationale: str


class AdVariant(BaseModel):
    headline: str
    body: str
    cta: str
    angle: str


class CampaignABCopy(BaseModel):
    variant_a: AdVariant
    variant_b: AdVariant


class CampaignTimelineWeek(BaseModel):
    week: str
    focus: str
    deliverables: list[str]


class CampaignKPIs(BaseModel):
    estimated_impressions: int = Field(..., ge=0)
    estimated_clicks: int = Field(..., ge=0)
    estimated_leads: int = Field(..., ge=0)
    estimated_cpl_inr: float = Field(..., ge=0)
    estimated_conversions: int = Field(..., ge=0)
    primary_kpis: list[str]
    disclaimer: str


class CampaignLLMOutput(BaseModel):
    campaign_name: str
    target_segments: list[CampaignSegment] = Field(..., min_length=2)
    recommended_channels: list[CampaignChannelSplit] = Field(..., min_length=2)
    core_messaging: str
    key_messages: list[str] = Field(..., min_length=3)
    ab_ad_copy: CampaignABCopy
    timeline: list[CampaignTimelineWeek] = Field(..., min_length=2)
    kpis_expected: CampaignKPIs


class CampaignGenerateRequest(BaseModel):
    goal: str = Field(..., min_length=3, max_length=200)
    budget: float = Field(..., gt=0)
    target_audience: str = Field(..., min_length=3, max_length=500)
    product: str = Field(..., min_length=2, max_length=200)
    duration: str = Field(default="4 Weeks", max_length=60)


class CampaignFollowupBridgeRequest(BaseModel):
    channel: Literal["WhatsApp", "Email"] = "WhatsApp"
    tone: Literal["friendly", "professional", "urgent"] = "friendly"
    language: LanguageType = "Hinglish"
    max_leads: int = Field(default=5, ge=1, le=20)


class CampaignOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    product: str
    goal: str
    budget: float
    duration: str
    target_audience: str
    target_segments: list
    recommended_channels: list
    core_messaging: str
    key_messages: list
    ab_ad_copy: dict
    timeline: list
    kpis_expected: dict
    generation_mode: str | None
    status: str
    simulated_impressions: int
    simulated_clicks: int
    simulated_conversions: int
    created_at: datetime
