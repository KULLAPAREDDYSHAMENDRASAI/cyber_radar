"""Event verification engine: verifies live page accessibility, future dates, format, and status."""
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

import httpx

from backend.app.services.event_normalizer import is_future_event
from backend.app.utils.logger import get_logger
from backend.app.utils.validators import sanitize_html_text, validate_safe_external_url

logger = get_logger("agents.verification")

_CANCELLED_CUES = ("event cancelled", "event has been cancelled", "event canceled", "this event is canceled", "cancelled:")
_POSTPONED_CUES = ("event postponed", "has been postponed", "rescheduled to", "postponed until")
_REG_CLOSED_CUES = ("registration closed", "registrations are closed", "sold out", "ticket sales ended")
_REG_OPEN_CUES = ("register now", "get tickets", "registration open", "apply now", "join event", "rsvp")


@dataclass
class VerificationReport:
    verification_status: str  # Verified, Partially Verified, Unverified, Cancelled, Postponed, Completed
    registration_status: str  # Registration Open, Registration Closed, Registration status unknown
    notes: str
    verified_at: datetime


async def verify_event_record(
    *,
    official_url: str,
    registration_url: Optional[str],
    start_datetime: Optional[datetime],
    end_datetime: Optional[datetime],
    event_format: str,
    latitude: Optional[float],
    longitude: Optional[float],
    online_details: str,
    check_live_http: bool = True,
) -> VerificationReport:
    """
    Verify an event rigorously without relying solely on AI inference.
    """
    now = datetime.now(timezone.utc)
    ok_official, clean_official = validate_safe_external_url(official_url, resolve_dns=False)
    if not ok_official:
        return VerificationReport(
            verification_status="Unverified",
            registration_status="Registration status unknown",
            notes=f"Official URL invalid or disallowed: {clean_official}",
            verified_at=now,
        )

    if not is_future_event(start_datetime, end_datetime):
        return VerificationReport(
            verification_status="Completed",
            registration_status="Registration Closed",
            notes="Event end/start date is in the past.",
            verified_at=now,
        )

    # Verify location / online details structurally
    fmt = (event_format or "").strip().capitalize()
    location_verified = False
    if fmt == "Physical":
        location_verified = latitude is not None and longitude is not None
    elif fmt == "Online":
        location_verified = bool(online_details and online_details.strip().lower() != "not specified")
    elif fmt == "Hybrid":
        location_verified = (latitude is not None and longitude is not None) or (
            bool(online_details and online_details.strip().lower() != "not specified")
        )

    page_reachable = False
    page_text_lower = ""
    http_note = "Live HTTP check skipped"

    if check_live_http:
        urls_to_check = [clean_official]
        if registration_url and registration_url != clean_official:
            ok_reg, clean_reg = validate_safe_external_url(registration_url, resolve_dns=False)
            if ok_reg:
                urls_to_check.append(clean_reg)

        try:
            async with httpx.AsyncClient(
                timeout=10.0,
                follow_redirects=True,
                headers={"User-Agent": "CyberEventRadar-Verifier/1.0"},
            ) as client:
                for target_url in urls_to_check:
                    resp = await client.get(target_url)
                    if 200 <= resp.status_code < 400:
                        page_reachable = True
                        page_text_lower += " " + sanitize_html_text(resp.text[:25000], max_len=6000).lower()
                        http_note = f"HTTP {resp.status_code} reachable"
                        break
                    http_note = f"HTTP {resp.status_code} on {target_url}"
        except Exception as exc:
            http_note = f"HTTP check unavailable ({type(exc).__name__})"

    # Detect cancellation / postponement from fetched page text
    if any(cue in page_text_lower for cue in _CANCELLED_CUES):
        return VerificationReport(
            verification_status="Cancelled",
            registration_status="Registration Closed",
            notes=f"Cancellation indicator detected on official page ({http_note}).",
            verified_at=now,
        )
    if any(cue in page_text_lower for cue in _POSTPONED_CUES):
        return VerificationReport(
            verification_status="Postponed",
            registration_status="Registration status unknown",
            notes=f"Postponement indicator detected on official page ({http_note}).",
            verified_at=now,
        )

    reg_status = "Registration status unknown"
    if any(cue in page_text_lower for cue in _REG_CLOSED_CUES):
        reg_status = "Registration Closed"
    elif any(cue in page_text_lower for cue in _REG_OPEN_CUES):
        reg_status = "Registration Open"

    has_date = start_datetime is not None
    if page_reachable and has_date and location_verified:
        return VerificationReport(
            verification_status="Verified",
            registration_status=reg_status,
            notes=f"Official page verified ({http_note}); future date & format/location confirmed.",
            verified_at=now,
        )
    if page_reachable or (has_date and location_verified):
        missing = []
        if not page_reachable:
            missing.append(http_note)
        if not has_date:
            missing.append("missing start date")
        if not location_verified:
            missing.append("incomplete venue/online details")
        return VerificationReport(
            verification_status="Partially Verified",
            registration_status=reg_status,
            notes=f"Partially verified ({'; '.join(missing)}).",
            verified_at=now,
        )
    return VerificationReport(
        verification_status="Unverified",
        registration_status=reg_status,
        notes=f"Unverified ({http_note}).",
        verified_at=now,
    )
