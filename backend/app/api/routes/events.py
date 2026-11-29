"""REST endpoints for Event CRUD, filtering, sorting, and pagination."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import asc, desc, or_
from sqlalchemy.orm import Session, selectinload

from backend.app.agents.resource_agent import recommend_resources_for_event
from backend.app.agents.verification_agent import verify_event_record
from backend.app.database import get_db
from backend.app.models.event import Event, Resource
from backend.app.models.location import Location
from backend.app.services.event_normalizer import ensure_utc, normalize_fee
from backend.app.services.geolocation import compute_location_distances, geocode_query
from backend.app.schemas.event import EventCreate, EventListResponse, EventOut, EventUpdate
from backend.app.utils.auth import require_authenticated_admin
from backend.app.utils.validators import canonicalize_url, sanitize_html_text, validate_safe_external_url

router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("", response_model=EventListResponse)
def list_events(
    q: Optional[str] = Query(default=None, max_length=200),
    location: Optional[str] = Query(default=None, max_length=100),
    max_distance_km: Optional[float] = Query(default=None, ge=0, le=5000),
    category: Optional[str] = Query(default=None, max_length=120),
    difficulty: Optional[str] = Query(default=None, max_length=50),
    event_format: Optional[str] = Query(default=None, max_length=50),
    is_free: Optional[bool] = Query(default=None),
    verification_status: Optional[str] = Query(default=None, max_length=50),
    registration_status: Optional[str] = Query(default=None, max_length=100),
    sort_by: str = Query(default="start_datetime"),
    sort_dir: str = Query(default="asc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Event)
        .options(
            selectinload(Event.resources),
            selectinload(Event.sources),
            selectinload(Event.changes),
        )
        .filter(Event.is_active.is_(True))
    )

    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Event.event_title.ilike(like),
                Event.organizer.ilike(like),
                Event.description.ilike(like),
                Event.category.ilike(like),
                Event.venue.ilike(like),
            )
        )
    if location:
        loc_l = location.strip().lower()
        if loc_l == "chennai":
            query = query.filter(Event.near_chennai.is_(True))
        elif loc_l in ("bengaluru", "bangalore"):
            query = query.filter(Event.near_bengaluru.is_(True))
        elif loc_l == "online":
            query = query.filter(Event.event_format.in_(["Online", "Hybrid"]))
        else:
            query = query.filter(Event.city.ilike(f"%{location.strip()}%"))

    if max_distance_km is not None:
        query = query.filter(
            or_(
                Event.distance_from_chennai <= max_distance_km,
                Event.distance_from_bengaluru <= max_distance_km,
            )
        )
    if category:
        query = query.filter(Event.category == category)
    if difficulty:
        query = query.filter(Event.difficulty == difficulty)
    if event_format:
        query = query.filter(Event.event_format == event_format)
    if is_free is not None:
        query = query.filter(Event.is_free.is_(is_free))
    if verification_status:
        query = query.filter(Event.verification_status == verification_status)
    if registration_status:
        query = query.filter(Event.registration_status == registration_status)

    direction = desc if sort_dir.lower() == "desc" else asc
    if sort_by == "relevance_score":
        query = query.order_by(direction(Event.relevance_score))
    elif sort_by == "registration_deadline":
        query = query.order_by(Event.registration_deadline.is_(None), direction(Event.registration_deadline))
    elif sort_by == "distance":
        query = query.order_by(
            Event.distance_from_chennai.is_(None),
            direction(Event.distance_from_chennai),
            Event.distance_from_bengaluru.is_(None),
            direction(Event.distance_from_bengaluru),
        )
    else:
        query = query.order_by(Event.start_datetime.is_(None), direction(Event.start_datetime))

    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    return EventListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/{event_id}", response_model=EventOut)
def get_event(event_id: int, db: Session = Depends(get_db)):
    event = (
        db.query(Event)
        .options(
            selectinload(Event.resources),
            selectinload(Event.sources),
            selectinload(Event.changes),
        )
        .filter(Event.id == event_id)
        .first()
    )
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return event


@router.post("", response_model=EventOut, status_code=status.HTTP_201_CREATED)
async def create_event(
    payload: EventCreate,
    _admin: str = Depends(require_authenticated_admin),
    db: Session = Depends(get_db),
):
    ok_off, clean_off = validate_safe_external_url(payload.official_url)
    if not ok_off:
        raise HTTPException(status_code=400, detail=f"Invalid official_url: {clean_off}")
    clean_reg = clean_off
    if payload.registration_url:
        ok_reg, reg_val = validate_safe_external_url(payload.registration_url)
        if not ok_reg:
            raise HTTPException(status_code=400, detail=f"Invalid registration_url: {reg_val}")
        clean_reg = reg_val

    lat, lon = None, None
    if payload.event_format in ("Physical", "Hybrid"):
        geo_query = ", ".join(p for p in [payload.city, payload.state, payload.country] if p) or payload.venue
        coords = await geocode_query(geo_query, db, allow_remote=True)
        if coords:
            lat, lon, _ = coords

    locations = db.query(Location).all()
    dist_info = compute_location_distances(lat, lon, locations)
    fee_str, is_free = normalize_fee(payload.fee, payload.is_free)
    start_utc = ensure_utc(payload.start_datetime)
    end_utc = ensure_utc(payload.end_datetime)

    ver = await verify_event_record(
        official_url=clean_off,
        registration_url=clean_reg,
        start_datetime=start_utc,
        end_datetime=end_utc,
        event_format=payload.event_format,
        latitude=lat,
        longitude=lon,
        online_details=payload.online_details,
        check_live_http=True,
    )

    ev = Event(
        source_event_id=payload.source_event_id or f"manual-{abs(hash(clean_off + payload.event_title))}",
        source_name=payload.source_name,
        event_title=sanitize_html_text(payload.event_title, max_len=500),
        organizer=sanitize_html_text(payload.organizer, max_len=300),
        description=sanitize_html_text(payload.description, max_len=3500),
        ai_summary=sanitize_html_text(payload.description, max_len=240) or payload.event_title,
        ai_explanation=sanitize_html_text(payload.description, max_len=1000),
        why_attend=f"Hands-on exposure to {payload.category}.",
        category=payload.category,
        event_type=payload.event_type,
        difficulty=payload.difficulty,
        start_datetime=start_utc,
        end_datetime=end_utc,
        timezone=payload.timezone,
        event_format=payload.event_format,
        venue=payload.venue,
        online_details=payload.online_details,
        city=payload.city,
        state=payload.state,
        country=payload.country,
        latitude=lat,
        longitude=lon,
        distance_from_chennai=dist_info["distance_from_chennai"],
        distance_from_bengaluru=dist_info["distance_from_bengaluru"],
        near_chennai=dist_info["near_chennai"],
        near_bengaluru=dist_info["near_bengaluru"],
        matched_locations=dist_info["matched_locations"],
        official_url=clean_off,
        registration_url=clean_reg,
        canonical_url=canonicalize_url(clean_off),
        registration_deadline=ensure_utc(payload.registration_deadline),
        fee=fee_str,
        is_free=is_free,
        certificate_available=payload.certificate_available,
        prize_info=payload.prize_info,
        networking_opportunities=payload.networking_opportunities,
        registration_status=ver.registration_status,
        verification_status=ver.verification_status,
        verification_notes=ver.notes,
        last_verified_at=ver.verified_at,
        relevance_score=75,
    )
    db.add(ev)
    db.flush()
    for res_item in recommend_resources_for_event(ev.category, ev.event_title, [ev.category]):
        db.add(Resource(event_id=ev.id, **res_item))
    db.commit()
    db.refresh(ev)
    return ev


@router.patch("/{event_id}", response_model=EventOut)
def update_event(
    event_id: int,
    payload: EventUpdate,
    _admin: str = Depends(require_authenticated_admin),
    db: Session = Depends(get_db),
):
    ev = db.query(Event).filter(Event.id == event_id).first()
    if not ev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    data = payload.model_dump(exclude_unset=True)
    if "official_url" in data and data["official_url"]:
        ok, clean = validate_safe_external_url(data["official_url"])
        if not ok:
            raise HTTPException(status_code=400, detail=f"Invalid official_url: {clean}")
        data["official_url"] = clean
        data["canonical_url"] = canonicalize_url(clean)
    if "registration_url" in data and data["registration_url"]:
        ok, clean = validate_safe_external_url(data["registration_url"])
        if not ok:
            raise HTTPException(status_code=400, detail=f"Invalid registration_url: {clean}")
        data["registration_url"] = clean
    for k, v in data.items():
        setattr(ev, k, v)
    db.commit()
    db.refresh(ev)
    return ev


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: int,
    _admin: str = Depends(require_authenticated_admin),
    db: Session = Depends(get_db),
):
    ev = db.query(Event).filter(Event.id == event_id).first()
    if not ev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    db.delete(ev)
    db.commit()
    return None
