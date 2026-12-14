from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ChannelType = Literal["WhatsApp", "Email"]
ToneType = Literal["friendly", "professional", "urgent"]
LanguageType = Literal["English", "Hindi", "Hinglish"]
FollowUpStatusType = Literal["Pending", "Approved", "Sent", "Skipped"]


class FollowUpDraftRequest(BaseModel):
    lead_id: int
    channel: ChannelType = "WhatsApp"
    tone: ToneType = "friendly"
    language: LanguageType = "English"
    custom_context: str | None = Field(default=None, max_length=500)


class SequenceCreateRequest(BaseModel):
    lead_id: int
    channel: ChannelType = "WhatsApp"
    tone: ToneType = "friendly"
    language: LanguageType = "English"
    replace_pending: bool = True


class FollowUpUpdateRequest(BaseModel):
    subject: str | None = Field(default=None, max_length=200)
    message_body: str = Field(..., min_length=3, max_length=5000)
    channel: ChannelType | None = None
    due_at: datetime | None = None


class FollowUpApproveRequest(BaseModel):
    send_now: bool = True
    demo_mode: bool = True


class FollowUpRejectRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=300)


class SimulateReplyRequest(BaseModel):
    channel: ChannelType = "WhatsApp"
    reply_text: str = Field(
        default="Thanks for following up! I am available this weekend to visit / discuss next steps.",
        min_length=2,
        max_length=1000,
    )


class FollowUpOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lead_id: int
    lead_name: str | None = None
    lead_phone: str | None = None
    lead_email: str | None = None
    lead_stage: str | None = None
    lead_score_tier: str | None = None
    lead_final_score: int | None = None
    lead_vertical: str | None = None

    channel: str
    subject: str | None
    message_body: str
    status: str
    tone: str
    language: str
    sequence_step: int
    sequence_label: str | None
    delivery_mode: str | None
    delivery_note: str | None
    generation_mode: str | None
    lead_stage_snapshot: str | None
    lead_score_snapshot: int | None
    due_at: datetime | None
    approved_at: datetime | None
    sent_at: datetime | None
    created_at: datetime


class NeedsAttentionLeadOut(BaseModel):
    id: int
    name: str
    phone: str | None
    email: str | None
    city: str | None
    business_vertical: str
    stage: str
    budget: float
    need: str | None
    final_score: int
    score_tier: str
    last_contacted_at: datetime | None
    last_replied_at: datetime | None
    days_waiting: int
    attention_reason: str | None
