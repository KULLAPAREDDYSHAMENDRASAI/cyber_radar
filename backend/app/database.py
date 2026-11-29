"""SQLAlchemy database engine, session lifecycle, and initial location/settings seeding."""
from pathlib import Path
from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker

from backend.app.config import settings

# Ensure SQLite data directory exists
if settings.DATABASE_URL.startswith("sqlite:///"):
    db_file = settings.DATABASE_URL.replace("sqlite:///", "", 1)
    if db_file != ":memory:":
        Path(db_file).resolve().parent.mkdir(parents=True, exist_ok=True)

connect_args = (
    {"check_same_thread": False, "timeout": 30}
    if settings.DATABASE_URL.startswith("sqlite")
    else {}
)

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)

if settings.DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA busy_timeout=5000;")
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI dependency yielding a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create tables and seed default search locations and settings (never fake events)."""
    from backend.app.models import (
        user,  # noqa: F401
        event,  # noqa: F401
        location,  # noqa: F401
        notification,  # noqa: F401
        settings as settings_model,  # noqa: F401
    )
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        from backend.app.models.location import Location
        from backend.app.models.settings import UserSettings

        # Seed default physical search locations: Chennai & Bengaluru (200 km radius)
        defaults = [
            {
                "city": "Chennai",
                "state": "Tamil Nadu",
                "country": "India",
                "latitude": 13.0827,
                "longitude": 80.2707,
                "search_radius_km": settings.DEFAULT_RADIUS_KM,
                "is_enabled": True,
                "is_default": True,
            },
            {
                "city": "Bengaluru",
                "state": "Karnataka",
                "country": "India",
                "latitude": 12.9716,
                "longitude": 77.5946,
                "search_radius_km": settings.DEFAULT_RADIUS_KM,
                "is_enabled": True,
                "is_default": True,
            },
        ]
        for item in defaults:
            exists = db.query(Location).filter(Location.city.ilike(item["city"])).first()
            if not exists:
                db.add(Location(**item))

        # Seed default UserSettings row if absent
        existing_settings = db.query(UserSettings).first()
        if not existing_settings:
            db.add(
                UserSettings(
                    notification_email="",
                    notification_frequency="daily",
                    notification_time="08:00",
                    timezone=settings.APP_TIMEZONE,
                    online_events_enabled=True,
                    email_notifications_enabled=False,
                    empty_digest_enabled=False,
                    free_events_only=False,
                    unattended_sending_approved=False,
                    preferred_categories=[
                        "Ethical Hacking",
                        "Penetration Testing",
                        "Web Application Security",
                        "Capture The Flag competitions",
                        "Cloud Security",
                        "AI Security",
                        "Red Teaming",
                        "Blue Teaming",
                    ],
                    preferred_difficulty=["Beginner", "Intermediate", "Advanced"],
                )
            )
        db.commit()
    finally:
        db.close()
