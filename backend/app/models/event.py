"""Event, Resource, EventSource, and EventChangeLog SQLAlchemy models."""
from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from backend.app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    source_event_id = Column(String(255), nullable=False, index=True)
    source_name = Column(String(120), nullable=False, index=True)
    event_title = Column(String(500), nullable=False, index=True)
    organizer = Column(String(300), default="Not specified", nullable=False)
    description = Column(Text, default="", nullable=False)

    # AI analysis fields
    ai_summary = Column(Text, default="", nullable=False)
    ai_explanation = Column(Text, default="", nullable=False)
    why_attend = Column(Text, default="", nullable=False)
    prerequisites = Column(Text, default="Not specified", nullable=False)
    preparation_topics = Column(JSON, default=list, nullable=False)
    ai_engine = Column(String(120), default="Not analyzed", nullable=False)

    # Classification
    category = Column(String(120), default="Cybersecurity Research", nullable=False, index=True)
    event_type = Column(String(120), default="Conferences", nullable=False)
    difficulty = Column(String(50), default="Intermediate", nullable=False, index=True)

    # Temporal
    start_datetime = Column(DateTime(timezone=True), nullable=True, index=True)
    end_datetime = Column(DateTime(timezone=True), nullable=True)
    timezone = Column(String(100), default="UTC", nullable=False)

    # Format & Venue
    event_format = Column(String(50), default="Online", nullable=False, index=True)  # Physical, Online, Hybrid
    venue = Column(String(500), default="Not specified", nullable=False)
    online_details = Column(Text, default="Not specified", nullable=False)
    city = Column(String(150), nullable=True, index=True)
    state = Column(String(150), nullable=True)
    country = Column(String(150), nullable=True)

    # Geolocation & Haversine distances
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    distance_from_chennai = Column(Float, nullable=True)
    distance_from_bengaluru = Column(Float, nullable=True)
    near_chennai = Column(Boolean, default=False, nullable=False, index=True)
    near_bengaluru = Column(Boolean, default=False, nullable=False, index=True)
    matched_locations = Column(JSON, default=list, nullable=False)  # [{city, distance_km}]

    # Registration & Links
    official_url = Column(String(1000), nullable=False)
    registration_url = Column(String(1000), nullable=True)
    canonical_url = Column(String(1000), nullable=True, index=True)
    registration_deadline = Column(DateTime(timezone=True), nullable=True, index=True)
    fee = Column(String(120), default="Not specified", nullable=False)
    is_free = Column(Boolean, nullable=True)
    certificate_available = Column(String(120), default="Not specified", nullable=False)
    prize_info = Column(String(300), default="Not specified", nullable=False)
    networking_opportunities = Column(String(300), default="Not specified", nullable=False)
    registration_status = Column(String(100), default="Registration status unknown", nullable=False)

    # Scoring & Verification
    relevance_score = Column(Integer, default=50, nullable=False, index=True)
    verification_status = Column(String(50), default="Unverified", nullable=False, index=True)
    verification_notes = Column(Text, default="", nullable=False)

    # Lifecycle
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    first_discovered_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    last_verified_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    resources = relationship("Resource", back_populates="event", cascade="all, delete-orphan")
    sources = relationship("EventSource", back_populates="event", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="event", cascade="all, delete-orphan")
    changes = relationship("EventChangeLog", back_populates="event", cascade="all, delete-orphan")


class Resource(Base):
    __tablename__ = "resources"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    resource_name = Column(String(255), nullable=False)
    resource_description = Column(Text, nullable=False)
    resource_url = Column(String(1000), nullable=False)
    relevance_to_event = Column(Text, default="", nullable=False)
    preparation_topic = Column(String(255), default="", nullable=False)

    event = relationship("Event", back_populates="resources")


class EventSource(Base):
    __tablename__ = "event_sources"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    source_name = Column(String(120), nullable=False)
    source_url = Column(String(1000), nullable=False)
    discovered_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    event = relationship("Event", back_populates="sources")


class EventChangeLog(Base):
    __tablename__ = "event_change_logs"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    field_changed = Column(String(100), nullable=False)
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    is_significant = Column(Boolean, default=False, nullable=False)
    notified = Column(Boolean, default=False, nullable=False)
    detected_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    event = relationship("Event", back_populates="changes")
