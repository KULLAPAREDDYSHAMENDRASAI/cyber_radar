"""Location management routes with live geocoding and radius recalculation."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models.event import Event
from backend.app.models.location import Location
from backend.app.schemas.location import LocationCreate, LocationOut, LocationUpdate
from backend.app.services.geolocation import compute_location_distances, geocode_query
from backend.app.utils.auth import require_authenticated_admin

router = APIRouter(prefix="/api/locations", tags=["locations"])


def _recalculate_all_event_distances(db: Session) -> None:
    locations = db.query(Location).all()
    events = db.query(Event).filter(Event.latitude.isnot(None), Event.longitude.isnot(None)).all()
    for ev in events:
        dist = compute_location_distances(ev.latitude, ev.longitude, locations)
        ev.distance_from_chennai = dist["distance_from_chennai"]
        ev.distance_from_bengaluru = dist["distance_from_bengaluru"]
        ev.near_chennai = dist["near_chennai"]
        ev.near_bengaluru = dist["near_bengaluru"]
        ev.matched_locations = dist["matched_locations"]
    db.commit()


@router.get("", response_model=List[LocationOut])
def list_locations(db: Session = Depends(get_db)):
    return db.query(Location).order_by(Location.is_default.desc(), Location.city.asc()).all()


@router.post("", response_model=LocationOut, status_code=status.HTTP_201_CREATED)
async def create_location(
    payload: LocationCreate,
    _admin: str = Depends(require_authenticated_admin),
    db: Session = Depends(get_db),
):
    existing = db.query(Location).filter(Location.city.ilike(payload.city.strip())).first()
    if existing:
        raise HTTPException(status_code=409, detail="Location already configured")

    lat, lon = payload.latitude, payload.longitude
    if lat is None or lon is None:
        query_str = ", ".join(p for p in [payload.city, payload.state, payload.country] if p)
        coords = await geocode_query(query_str, db, allow_remote=True)
        if not coords:
            raise HTTPException(
                status_code=400,
                detail=f"Could not geocode city '{payload.city}'. Provide coordinates or refine city/country.",
            )
        lat, lon, _ = coords

    loc = Location(
        city=payload.city.strip(),
        state=payload.state.strip() if payload.state else None,
        country=payload.country.strip(),
        latitude=lat,
        longitude=lon,
        search_radius_km=payload.search_radius_km,
        is_enabled=payload.is_enabled,
        is_default=False,
    )
    db.add(loc)
    db.commit()
    db.refresh(loc)
    _recalculate_all_event_distances(db)
    return loc


@router.patch("/{location_id}", response_model=LocationOut)
def update_location(
    location_id: int,
    payload: LocationUpdate,
    _admin: str = Depends(require_authenticated_admin),
    db: Session = Depends(get_db),
):
    loc = db.query(Location).filter(Location.id == location_id).first()
    if not loc:
        raise HTTPException(status_code=404, detail="Location not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(loc, k, v)
    db.commit()
    db.refresh(loc)
    _recalculate_all_event_distances(db)
    return loc


@router.delete("/{location_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_location(
    location_id: int,
    _admin: str = Depends(require_authenticated_admin),
    db: Session = Depends(get_db),
):
    loc = db.query(Location).filter(Location.id == location_id).first()
    if not loc:
        raise HTTPException(status_code=404, detail="Location not found")
    if loc.is_default:
        raise HTTPException(
            status_code=400,
            detail="Default reference cities (Chennai / Bengaluru) cannot be deleted; disable them instead.",
        )
    db.delete(loc)
    db.commit()
    _recalculate_all_event_distances(db)
    return None
