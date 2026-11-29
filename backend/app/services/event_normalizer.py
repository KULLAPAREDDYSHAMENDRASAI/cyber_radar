"""Event normalization, timezone conversion, and fee classification."""
from datetime import datetime, timezone
from typing import Optional
from zoneinfo import ZoneInfo

from backend.app.utils.validators import sanitize_html_text


def ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def convert_to_timezone(dt: Optional[datetime], target_tz: str = "Asia/Kolkata") -> Optional[datetime]:
    """Convert a datetime safely to the user's configured timezone."""
    if dt is None:
        return None
    utc_dt = ensure_utc(dt)
    try:
        tz = ZoneInfo(target_tz)
    except Exception:
        tz = ZoneInfo("Asia/Kolkata")
    return utc_dt.astimezone(tz)


def format_datetime_in_tz(dt: Optional[datetime], target_tz: str = "Asia/Kolkata") -> str:
    converted = convert_to_timezone(dt, target_tz)
    if converted is None:
        return "Not specified"
    return converted.strftime("%d %b %Y, %I:%M %p %Z")


def is_future_event(start_dt: Optional[datetime], end_dt: Optional[datetime] = None) -> bool:
    """Confirm the event has not already completed."""
    now = datetime.now(timezone.utc)
    ref = ensure_utc(end_dt) or ensure_utc(start_dt)
    if ref is None:
        # Unknown date cannot be confirmed as past; handled by verification engine as Partially Verified
        return True
    return ref >= now


def normalize_fee(raw_fee: Optional[str], is_free_hint: Optional[bool] = None) -> tuple[str, Optional[bool]]:
    if is_free_hint is True:
        return "Free", True
    if not raw_fee or raw_fee.strip().lower() in ("not specified", "unknown", ""):
        return "Not specified", is_free_hint
    cleaned = sanitize_html_text(raw_fee, max_len=100)
    lower = cleaned.lower()
    if any(tok in lower for tok in ("free", "no cost", "complimentary", "0.00", "₹0", "$0")):
        return "Free", True
    if any(ch.isdigit() for ch in cleaned):
        return cleaned, False
    return cleaned, is_free_hint
