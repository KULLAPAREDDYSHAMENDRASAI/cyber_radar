"""Notification and SearchLog SQLAlchemy models."""
from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from backend.app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=True, index=True)
    notification_type = Column(String(80), nullable=False)  # daily_digest, deadline_alert, change_alert, test_email
    recipient = Column(String(320), nullable=False)
    subject = Column(String(500), nullable=False, default="")
    email_sent_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    notification_status = Column(String(50), nullable=False, default="sent")  # sent, failed, previewed
    error_message = Column(Text, nullable=True)

    event = relationship("Event", back_populates="notifications")


class SearchLog(Base):
    __tablename__ = "search_logs"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String(64), nullable=False, index=True)
    source_name = Column(String(120), nullable=False, index=True)
    search_started_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    search_completed_at = Column(DateTime(timezone=True), nullable=True)
    events_found = Column(Integer, default=0, nullable=False)
    events_added = Column(Integer, default=0, nullable=False)
    events_updated = Column(Integer, default=0, nullable=False)
    events_verified = Column(Integer, default=0, nullable=False)
    events_rejected = Column(Integer, default=0, nullable=False)
    errors = Column(Text, nullable=True)
    status = Column(String(50), nullable=False, default="running")  # success, partial, unavailable, failed, running
