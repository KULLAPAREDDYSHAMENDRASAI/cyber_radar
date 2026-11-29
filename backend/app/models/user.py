"""User and admin credential SQLAlchemy models."""
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime
from backend.app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(320), unique=True, nullable=False, index=True)
    display_name = Column(String(200), nullable=True)
    role = Column(String(50), default="student", nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)


class AdminCredential(Base):
    """Stores salted scrypt hash for first-run claimed admin passcode when ADMIN_PASSCODE env is unset."""
    __tablename__ = "admin_credentials"

    id = Column(Integer, primary_key=True, index=True)
    passcode_hash = Column(String(256), nullable=False)
    salt = Column(String(64), nullable=False)
    claimed_by_email = Column(String(320), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)
