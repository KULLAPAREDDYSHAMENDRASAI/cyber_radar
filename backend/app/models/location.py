"""Location and GeocodeCache SQLAlchemy models."""
from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String
from backend.app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Location(Base):
    __tablename__ = "locations"

    id = Column(Integer, primary_key=True, index=True)
    city = Column(String(150), nullable=False, unique=True, index=True)
    state = Column(String(150), nullable=True)
    country = Column(String(150), nullable=False, default="India")
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    search_radius_km = Column(Float, nullable=False, default=200.0)
    is_enabled = Column(Boolean, nullable=False, default=True)
    is_default = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)


class GeocodeCache(Base):
    """Persistent cache for geocoded venue queries to respect Nominatim rate limits and policies."""
    __tablename__ = "geocode_cache"

    id = Column(Integer, primary_key=True, index=True)
    query = Column(String(500), nullable=False, unique=True, index=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    display_name = Column(String(500), nullable=True)
    provider = Column(String(50), default="nominatim", nullable=False)
    resolved = Column(Boolean, default=False, nullable=False)
    cached_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
