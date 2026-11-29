"""Duplicate detection and significant change tracking service."""
from datetime import datetime, timezone
from difflib import SequenceMatcher
from typing import Optional

from sqlalchemy.orm import Session

from backend.app.models.event import Event, EventChangeLog, EventSource
from backend.app.utils.validators import canonicalize_url


def title_similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, (a or "").strip().lower(), (b or "").strip().lower()).ratio()


def find_duplicate_event(
    db: Session,
    *,
    source_name: str,
    source_event_id: str,
    official_url: str,
    event_title: str,
    organizer: str,
    start_datetime: Optional[datetime],
    venue: str,
) -> Optional[Event]:
    """
    Detect duplicate events using:
    1. Source event ID
    2. Canonical event URL
    3. Title similarity + organizer + date + venue
    """
    # 1. Exact source_name + source_event_id
    by_source = (
        db.query(Event)
        .filter(Event.source_name == source_name, Event.source_event_id == source_event_id)
        .first()
    )
    if by_source:
        return by_source

    # 2. Canonical URL match
    canon = canonicalize_url(official_url)
    by_url = db.query(Event).filter(Event.canonical_url == canon).first()
    if by_url:
        return by_url

    # 3. Title similarity + date/organizer/venue heuristic
    candidates = db.query(Event).filter(Event.is_active.is_(True)).all()
    for ev in candidates:
        sim = title_similarity(event_title, ev.event_title)
        if sim < 0.86:
            continue
        same_org = (
            organizer.lower() == ev.organizer.lower()
            or organizer == "Not specified"
            or ev.organizer == "Not specified"
        )
        same_day = True
        if start_datetime and ev.start_datetime:
            same_day = start_datetime.date() == ev.start_datetime.date()
        same_venue = (
            venue.lower() == ev.venue.lower()
            or venue == "Not specified"
            or ev.venue == "Not specified"
            or sim >= 0.94
        )
        if same_day and (same_org or same_venue):
            return ev
    return None


def record_source_reference(db: Session, event: Event, source_name: str, source_url: str) -> None:
    exists = (
        db.query(EventSource)
        .filter(EventSource.event_id == event.id, EventSource.source_name == source_name)
        .first()
    )
    if not exists:
        db.add(
            EventSource(
                event_id=event.id,
                source_name=source_name,
                source_url=source_url,
                discovered_at=datetime.now(timezone.utc),
            )
        )


def detect_and_record_changes(db: Session, existing: Event, updates: dict) -> list[EventChangeLog]:
    """Compare incoming updates with existing record and log significant changes."""
    significant_fields = {
        "verification_status",
        "start_datetime",
        "registration_deadline",
        "venue",
        "event_format",
        "online_details",
    }
    recorded: list[EventChangeLog] = []
    for field_name, new_val in updates.items():
        if not hasattr(existing, field_name) or new_val is None:
            continue
        old_val = getattr(existing, field_name)
        if str(old_val) == str(new_val):
            continue

        is_sig = False
        if field_name == "verification_status" and new_val in ("Cancelled", "Postponed"):
            is_sig = True
        elif field_name in ("start_datetime", "registration_deadline", "venue"):
            if old_val not in (None, "Not specified", "") and str(old_val) != str(new_val):
                is_sig = True
        elif field_name in ("event_format", "online_details"):
            if str(old_val).lower() in ("online", "hybrid") and str(new_val).lower() == "physical":
                is_sig = True

        if field_name in significant_fields and is_sig:
            log_entry = EventChangeLog(
                event_id=existing.id,
                field_changed=field_name,
                old_value=str(old_val) if old_val is not None else None,
                new_value=str(new_val) if new_val is not None else None,
                is_significant=True,
                notified=False,
            )
            db.add(log_entry)
            recorded.append(log_entry)

        setattr(existing, field_name, new_val)
    return recorded
