"""UserSettings SQLAlchemy model."""
from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Integer, JSON, String
from backend.app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UserSettings(Base):
    __tablename__ = "user_settings"

    id = Column(Integer, primary_key=True, index=True)
    notification_email = Column(String(320), default="", nullable=False)
    notification_frequency = Column(String(40), default="daily", nullable=False)  # daily, weekdays, manual
    notification_time = Column(String(10), default="08:00", nullable=False)
    timezone = Column(String(100), default="Asia/Kolkata", nullable=False)
    online_events_enabled = Column(Boolean, default=True, nullable=False)
    email_notifications_enabled = Column(Boolean, default=False, nullable=False)
    empty_digest_enabled = Column(Boolean, default=False, nullable=False)
    free_events_only = Column(Boolean, default=False, nullable=False)
    unattended_sending_approved = Column(Boolean, default=False, nullable=False)
    preferred_categories = Column(JSON, default=list, nullable=False)
    preferred_difficulty = Column(JSON, default=list, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)
