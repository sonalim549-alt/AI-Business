from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

StageType = Literal["New", "Contacted", "Qualified", "Won", "Lost"]
UrgencyType = Literal["Low", "Medium", "High"]
VerticalType = Literal["Real Estate", "Coaching Institute"]
ActivityType = Literal["note", "stage_change", "created", "call", "whatsapp", "email", "meeting"]


class LeadActivityCreate(BaseModel):
    activity_type: ActivityType = "note"
    content: str = Field(..., min_length=1, max_length=2000)


class LeadActivityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lead_id: int
    activity_type: str
    content: str
    created_at: datetime


class LeadBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    email: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=30)
    company: str | None = Field(default=None, max_length=150)
    city: str | None = Field(default=None, max_length=80)
    business_vertical: VerticalType = "Real Estate"
    source: str = Field(default="Website", max_length=50)
    stage: StageType = "New"
    budget: float = Field(default=0.0, ge=0.0)
    need: str | None = None
    urgency: UrgencyType = "Medium"
    raw_message: str | None = None
    email_opens: int = Field(default=0, ge=0)
    site_visits: int = Field(default=0, ge=0)
    replies_count: int = Field(default=0, ge=0)
    response_time_hours: float | None = Field(default=None, ge=0.0)


class LeadCreate(LeadBase):
    allow_duplicate: bool = False


class LeadUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    email: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=30)
    company: str | None = Field(default=None, max_length=150)
    city: str | None = Field(default=None, max_length=80)
    business_vertical: VerticalType | None = None
    source: str | None = Field(default=None, max_length=50)
    stage: StageType | None = None
    budget: float | None = Field(default=None, ge=0.0)
    need: str | None = None
    urgency: UrgencyType | None = None
    raw_message: str | None = None
    email_opens: int | None = Field(default=None, ge=0)
    site_visits: int | None = Field(default=None, ge=0)
    replies_count: int | None = Field(default=None, ge=0)
    response_time_hours: float | None = Field(default=None, ge=0.0)


class LeadStageUpdate(BaseModel):
    stage: StageType
    note: str | None = Field(default=None, max_length=1000)


class LeadOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str | None
    phone: str | None
    company: str | None
    city: str | None
    business_vertical: str
    source: str
    stage: str
    budget: float
    need: str | None
    urgency: str
    raw_message: str | None
    email_opens: int
    site_visits: int
    replies_count: int
    response_time_hours: float | None
    rules_score: int
    ml_score: int
    final_score: int
    score_tier: str
    score_reason: str | None
    last_contacted_at: datetime | None
    last_replied_at: datetime | None
    created_at: datetime
    updated_at: datetime


class LeadDetailOut(LeadOut):
    activities: list[LeadActivityOut] = []


class LeadListResponse(BaseModel):
    total: int
    items: list[LeadOut]


class MessageExtractRequest(BaseModel):
    raw_message: str = Field(..., min_length=5, max_length=5000)
    source: str = Field(default="WhatsApp", max_length=50)
    auto_create: bool = True
    allow_duplicate: bool = False


class MessageExtractResponse(BaseModel):
    extracted: dict
    extraction_mode: str
    created: bool
    duplicate_found: bool
    duplicate_lead_id: int | None = None
    message: str
    lead: LeadDetailOut | None = None


class CSVImportDuplicate(BaseModel):
    row: int
    name: str
    reason: str


class CSVImportError(BaseModel):
    row: int
    reason: str


class CSVImportResponse(BaseModel):
    total_rows: int
    created_count: int
    skipped_duplicates_count: int
    error_count: int
    created_ids: list[int]
    duplicates: list[CSVImportDuplicate]
    errors: list[CSVImportError]
