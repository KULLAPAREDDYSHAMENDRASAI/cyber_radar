"""Geolocation, Nominatim caching, and Haversine distance calculations."""
import asyncio
import math
import time
from typing import Optional

from geopy.geocoders import Nominatim
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.models.location import GeocodeCache, Location
from backend.app.utils.logger import get_logger

logger = get_logger("services.geolocation")

EARTH_RADIUS_KM = 6371.0

# Exact reference coordinates for default Indian hubs
KNOWN_CITY_COORDS: dict[str, tuple[float, float, str, str, str]] = {
    "chennai": (13.0827, 80.2707, "Chennai", "Tamil Nadu", "India"),
    "madras": (13.0827, 80.2707, "Chennai", "Tamil Nadu", "India"),
    "bengaluru": (12.9716, 77.5946, "Bengaluru", "Karnataka", "India"),
    "bangalore": (12.9716, 77.5946, "Bengaluru", "Karnataka", "India"),
    "hyderabad": (17.3850, 78.4867, "Hyderabad", "Telangana", "India"),
    "mumbai": (19.0760, 72.8777, "Mumbai", "Maharashtra", "India"),
    "pune": (18.5204, 73.8567, "Pune", "Maharashtra", "India"),
    "new delhi": (28.6139, 77.2090, "New Delhi", "Delhi", "India"),
    "delhi": (28.6139, 77.2090, "Delhi", "Delhi", "India"),
    "vellore": (12.9165, 79.1325, "Vellore", "Tamil Nadu", "India"),
    "puducherry": (11.9416, 79.8083, "Puducherry", "Puducherry", "India"),
    "pondicherry": (11.9416, 79.8083, "Puducherry", "Puducherry", "India"),
    "mysuru": (12.2958, 76.6394, "Mysuru", "Karnataka", "India"),
    "mysore": (12.2958, 76.6394, "Mysuru", "Karnataka", "India"),
    "coimbatore": (11.0168, 76.9558, "Coimbatore", "Tamil Nadu", "India"),
    "hosur": (12.7409, 77.8253, "Hosur", "Tamil Nadu", "India"),
    "tumakuru": (13.3379, 77.1173, "Tumakuru", "Karnataka", "India"),
    "kanchipuram": (12.8342, 79.7036, "Kanchipuram", "Tamil Nadu", "India"),
    "tirupati": (13.6288, 79.4192, "Tirupati", "Andhra Pradesh", "India"),
}

_NOMINATIM_LOCK = asyncio.Lock()
_LAST_NOMINATIM_CALL = 0.0


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate straight-line great-circle distance in kilometres using the Haversine formula."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return round(EARTH_RADIUS_KM * c, 2)


async def geocode_query(
    query: str,
    db: Session,
    allow_remote: bool = True,
) -> Optional[tuple[float, float, str]]:
    """Geocode a venue or city query with SQLite caching and Nominatim rate limiting."""
    cleaned = (query or "").strip()
    if not cleaned or cleaned.lower() in {"not specified", "online", "online event", "virtual", "remote"}:
        return None

    norm_key = cleaned.lower()
    # Fast check against exact known Indian cities if single city token or direct match
    if norm_key in KNOWN_CITY_COORDS:
        lat, lon, city, state, country = KNOWN_CITY_COORDS[norm_key]
        return (lat, lon, f"{city}, {state}, {country}")

    # Check persistent GeocodeCache
    cached = db.query(GeocodeCache).filter(GeocodeCache.query == norm_key).first()
    if cached:
        if cached.resolved and cached.latitude is not None and cached.longitude is not None:
            return (cached.latitude, cached.longitude, cached.display_name or cleaned)
        return None

    # Check substring match for known hub cities when query is e.g. "IIT Madras, Chennai, India"
    for key, (lat, lon, city, state, country) in KNOWN_CITY_COORDS.items():
        if f", {key}" in norm_key or norm_key.startswith(f"{key},") or f" {key}," in norm_key or norm_key.endswith(f" {key}"):
            db.add(
                GeocodeCache(
                    query=norm_key,
                    latitude=lat,
                    longitude=lon,
                    display_name=f"{city}, {state}, {country}",
                    provider="known_city_fallback" if not allow_remote else "known_city_match",
                    resolved=True,
                )
            )
            db.commit()
            return (lat, lon, f"{city}, {state}, {country}")

    if not allow_remote:
        return None

    global _LAST_NOMINATIM_CALL
    async with _NOMINATIM_LOCK:
        elapsed = time.monotonic() - _LAST_NOMINATIM_CALL
        if elapsed < 1.1:
            await asyncio.sleep(1.1 - elapsed)
        try:
            geolocator = Nominatim(user_agent=settings.NOMINATIM_USER_AGENT, timeout=8)
            location = await asyncio.to_thread(geolocator.geocode, cleaned)
            _LAST_NOMINATIM_CALL = time.monotonic()
            if location:
                db.add(
                    GeocodeCache(
                        query=norm_key,
                        latitude=float(location.latitude),
                        longitude=float(location.longitude),
                        display_name=str(location.address)[:480],
                        provider="nominatim",
                        resolved=True,
                    )
                )
                db.commit()
                return (float(location.latitude), float(location.longitude), str(location.address))
            db.add(GeocodeCache(query=norm_key, provider="nominatim", resolved=False))
            db.commit()
        except Exception as exc:
            logger.warning(f"Nominatim geocoding failed for '{cleaned}': {exc}")
            _LAST_NOMINATIM_CALL = time.monotonic()
    return None


def compute_location_distances(
    lat: Optional[float],
    lon: Optional[float],
    locations: list[Location],
) -> dict:
    """Compute Haversine distances from event coordinates to all configured locations."""
    result = {
        "distance_from_chennai": None,
        "distance_from_bengaluru": None,
        "near_chennai": False,
        "near_bengaluru": False,
        "matched_locations": [],
        "within_any_enabled_radius": False,
    }
    if lat is None or lon is None:
        return result

    for loc in locations:
        dist = haversine_km(lat, lon, loc.latitude, loc.longitude)
        city_lower = loc.city.strip().lower()
        if city_lower == "chennai":
            result["distance_from_chennai"] = dist
            if loc.is_enabled and dist <= loc.search_radius_km:
                result["near_chennai"] = True
        elif city_lower in ("bengaluru", "bangalore"):
            result["distance_from_bengaluru"] = dist
            if loc.is_enabled and dist <= loc.search_radius_km:
                result["near_bengaluru"] = True

        if loc.is_enabled and dist <= loc.search_radius_km:
            result["within_any_enabled_radius"] = True
            result["matched_locations"].append(
                {
                    "city": loc.city,
                    "distance_km": dist,
                    "radius_km": loc.search_radius_km,
                }
            )
    return result
