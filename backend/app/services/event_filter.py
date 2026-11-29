"""Physical radius and global online event filtering rules."""
from typing import Optional

from backend.app.models.location import Location
from backend.app.models.settings import UserSettings
from backend.app.services.geolocation import compute_location_distances

_EXPLICIT_ONLINE_MARKERS = (
    "online", "virtual", "remote", "webinar", "webcast", "zoom", "google meet",
    "microsoft teams", "discord", "twitch", "youtube live", "livestream", "ctftime",
)


def is_explicitly_online_verified(
    event_format: str,
    online_details: str,
    venue: str,
) -> bool:
    """Verify online/hybrid participation without assuming online merely from a web registration link."""
    fmt = (event_format or "").strip().lower()
    if fmt not in ("online", "hybrid"):
        return False
    combined = f"{online_details or ''} {venue or ''}".lower()
    if any(marker in combined for marker in _EXPLICIT_ONLINE_MARKERS):
        return True
    return fmt == "online" and bool(online_details and online_details.strip().lower() != "not specified")


def evaluate_event_inclusion(
    *,
    event_format: str,
    online_details: str,
    venue: str,
    latitude: Optional[float],
    longitude: Optional[float],
    locations: list[Location],
    user_settings: Optional[UserSettings],
    is_free: Optional[bool],
) -> tuple[bool, str, dict]:
    """
    Decide whether an event passes physical radius or global online discovery rules.

    Rule: Do not include an offline event when its location cannot be verified
    sufficiently to establish that it falls within the configured radius.
    """
    distances = compute_location_distances(latitude, longitude, locations)
    fmt = (event_format or "Physical").strip().capitalize()
    online_ok = is_explicitly_online_verified(fmt, online_details, venue)

    if user_settings and user_settings.free_events_only and is_free is False:
        return False, "Excluded by free-events-only preference", distances

    if fmt == "Physical":
        if latitude is None or longitude is None:
            return False, "Offline event excluded: venue coordinates could not be verified", distances
        if not distances["within_any_enabled_radius"]:
            return False, "Offline event excluded: venue is outside configured search radius", distances
        return True, "Included: verified within physical search radius", distances

    if fmt == "Hybrid":
        if distances["within_any_enabled_radius"]:
            return True, "Included: hybrid event within physical search radius", distances
        if online_ok and (not user_settings or user_settings.online_events_enabled):
            return True, "Included: hybrid event with verified remote attendance", distances
        return False, "Hybrid event excluded: neither within radius nor verified online", distances

    # Online
    if user_settings and not user_settings.online_events_enabled:
        return False, "Online event excluded by user preferences", distances
    if not online_ok:
        return False, "Online participation details could not be verified", distances
    return True, "Included: global online cybersecurity event", distances
