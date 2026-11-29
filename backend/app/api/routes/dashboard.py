"""Dashboard statistics and upcoming opportunities routes."""
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload

from backend.app.database import get_db
from backend.app.models.event import Event
from backend.app.models.notification import SearchLog
from backend.app.scheduler.jobs import get_scheduler_status
from backend.app.schemas.event import EventOut

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats")
def get_dashboard_stats(db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    recent_cutoff = now - timedelta(hours=24)
    deadline_cutoff = now + timedelta(days=10)

    active_q = db.query(Event).filter(Event.is_active.is_(True))
    total_events = active_q.count()
    upcoming_events = active_q.filter(
        (Event.start_datetime >= now) | (Event.start_datetime.is_(None))
    ).count()
    nearby_events = active_q.filter(
        (Event.near_chennai.is_(True)) | (Event.near_bengaluru.is_(True))
    ).count()
    chennai_events = active_q.filter(Event.near_chennai.is_(True)).count()
    bengaluru_events = active_q.filter(Event.near_bengaluru.is_(True)).count()
    online_events = active_q.filter(Event.event_format.in_(["Online", "Hybrid"])).count()
    verified_events = active_q.filter(Event.verification_status == "Verified").count()
    new_events = active_q.filter(Event.first_discovered_at >= recent_cutoff).count()
    upcoming_deadlines = active_q.filter(
        Event.registration_deadline.isnot(None),
        Event.registration_deadline >= now,
        Event.registration_deadline <= deadline_cutoff,
    ).count()

    category_rows = (
        db.query(Event.category, func.count(Event.id))
        .filter(Event.is_active.is_(True))
        .group_by(Event.category)
        .order_by(func.count(Event.id).desc())
        .all()
    )
    format_rows = (
        db.query(Event.event_format, func.count(Event.id))
        .filter(Event.is_active.is_(True))
        .group_by(Event.event_format)
        .all()
    )

    last_log = (
        db.query(SearchLog)
        .order_by(SearchLog.search_started_at.desc(), SearchLog.id.desc())
        .first()
    )

    return {
        "total_events": total_events,
        "upcoming_events": upcoming_events,
        "nearby_events": nearby_events,
        "chennai_events": chennai_events,
        "bengaluru_events": bengaluru_events,
        "online_events": online_events,
        "verified_events": verified_events,
        "new_events": new_events,
        "upcoming_deadlines": upcoming_deadlines,
        "categories": [{"name": row[0], "count": row[1]} for row in category_rows],
        "formats": [{"name": row[0], "count": row[1]} for row in format_rows],
        "scheduler": get_scheduler_status(),
        "last_search_at": last_log.search_started_at.isoformat() if last_log else None,
    }


@router.get("/upcoming")
def get_upcoming_events(limit: int = 12, db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    events = (
        db.query(Event)
        .options(
            selectinload(Event.resources),
            selectinload(Event.sources),
            selectinload(Event.changes),
        )
        .filter(
            Event.is_active.is_(True),
            (Event.start_datetime >= now) | (Event.start_datetime.is_(None)),
        )
        .order_by(Event.relevance_score.desc(), Event.start_datetime.asc())
        .limit(min(limit, 50))
        .all()
    )
    return [EventOut.model_validate(ev) for ev in events]
