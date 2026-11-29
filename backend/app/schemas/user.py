"""Pydantic schemas for user settings, notifications, and authentication."""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class UserSettingsUpdate(BaseModel):
    notification_email: Optional[str] = Field(default=None, max_length=320)
    notification_frequency: Optional[str] = Field(default=None, max_length=40)
    notification_time: Optional[str] = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    timezone: Optional[str] = Field(default=None, max_length=100)
    online_events_enabled: Optional[bool] = None
    email_notifications_enabled: Optional[bool] = None
    empty_digest_enabled: Optional[bool] = None
    free_events_only: Optional[bool] = None
    unattended_sending_approved: Optional[bool] = None
    preferred_categories: Optional[List[str]] = None
    preferred_difficulty: Optional[List[str]] = None


class UserSettingsOut(BaseModel):
    id: int
    notification_email: str
    notification_frequency: str
    notification_time: str
    timezone: str
    online_events_enabled: bool
    email_notifications_enabled: bool
    empty_digest_enabled: bool
    free_events_only: bool
    unattended_sending_approved: bool
    preferred_categories: List[str]
    preferred_difficulty: List[str]
    updated_at: datetime

    model_config = {"from_attributes": True}


class NotificationOut(BaseModel):
    id: int
    event_id: Optional[int]
    notification_type: str
    recipient: str
    subject: str
    email_sent_at: datetime
    notification_status: str
    error_message: Optional[str]

    model_config = {"from_attributes": True}


class SearchLogOut(BaseModel):
    id: int
    run_id: str
    source_name: str
    search_started_at: datetime
    search_completed_at: Optional[datetime]
    events_found: int
    events_added: int
    events_updated: int
    events_verified: int
    events_rejected: int
    errors: Optional[str]
    status: str

    model_config = {"from_attributes": True}


class AdminAuthRequest(BaseModel):
    passcode: str = Field(..., min_length=6, max_length=128)
    email: Optional[str] = Field(default=None, max_length=320)


class TestEmailRequest(BaseModel):
    recipient_email: str = Field(..., min_length=5, max_length=320)
    confirmed_by_user: bool = False


class SendDigestRequest(BaseModel):
    recipient_email: Optional[str] = Field(default=None, max_length=320)
    confirmed_by_user: bool = False
    preview_only: bool = False
