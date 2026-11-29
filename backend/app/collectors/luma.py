"""Luma public event discovery connector (JSON-LD and public discover endpoints)."""
from datetime import datetime, timezone
from typing import List, Optional

from backend.app.collectors.base_collector import BaseCollector, RawEventCandidate
from backend.app.utils.validators import validate_safe_external_url

_SECURITY_TERMS = (
    "cyber", "security", "infosec", "owasp", "bsides", "ctf", "hacking",
    "appsec", "devsecops", "cloud security", "ai security", "red team",
    "blue team", "threat", "bug bounty", "pentest", "osint",
)


class LumaCollector(BaseCollector):
    source_name = "Luma"
    DISCOVER_URLS = [
        "https://lu.ma/bengaluru",
        "https://lu.ma/chennai",
        "https://lu.ma/tech",
    ]

    async def _fetch_events(self) -> List[RawEventCandidate]:
        candidates: List[RawEventCandidate] = []
        seen_urls: set[str] = set()

        for url in self.DISCOVER_URLS:
            try:
                resp = await self.request_with_retry("GET", url)
            except Exception:
                continue
            ld_events = self.extract_json_ld_events(resp.text)
            for item in ld_events:
                title = (item.get("name") or "").strip()
                desc = self.clean_text(item.get("description") or "")
                combined = f"{title} {desc}".lower()
                if not title or not any(term in combined for term in _SECURITY_TERMS):
                    continue

                ev_url = (item.get("url") or "").strip()
                ok_url, clean_url = validate_safe_external_url(ev_url)
                if not ok_url or clean_url in seen_urls:
                    continue
                seen_urls.add(clean_url)

                loc = item.get("location") or {}
                event_format, venue, city, state, country, online_details = _parse_ld_location(loc, item)
                org = item.get("organizer") or {}
                org_name = org.get("name", "Luma Community Organizer") if isinstance(org, dict) else "Luma Community Organizer"

                candidates.append(
                    RawEventCandidate(
                        source_event_id=f"luma-{clean_url.rsplit('/', 1)[-1]}",
                        source_name=self.source_name,
                        source_url=clean_url,
                        event_title=title,
                        organizer=org_name,
                        description=desc or title,
                        start_datetime=_parse_dt(item.get("startDate")),
                        end_datetime=_parse_dt(item.get("endDate")),
                        timezone="Asia/Kolkata" if "chennai" in url or "bengaluru" in url else "UTC",
                        event_format=event_format,
                        venue=venue,
                        online_details=online_details,
                        city=city,
                        state=state,
                        country=country,
                        official_url=clean_url,
                        registration_url=clean_url,
                        category_hint="Cybersecurity Research",
                        event_type_hint="Community meetups",
                    )
                )
        return candidates


def _parse_ld_location(loc, item) -> tuple[str, str, Optional[str], Optional[str], Optional[str], str]:
    mode = str(item.get("eventAttendanceMode") or "").lower()
    if isinstance(loc, list) and loc:
        loc = loc[0]
    if isinstance(loc, dict):
        loc_type = str(loc.get("@type") or "").lower()
        if "virtual" in loc_type or "onlineevent" in mode:
            return ("Online", "Online Event", None, None, None, str(loc.get("url") or "Online participation via Luma"))
        addr = loc.get("address") or {}
        if isinstance(addr, dict):
            city = addr.get("addressLocality")
            state = addr.get("addressRegion")
            country = addr.get("addressCountry")
            venue_parts = [loc.get("name"), addr.get("streetAddress"), city, state, country]
            venue = ", ".join(str(p) for p in venue_parts if p) or "Not specified"
            fmt = "Hybrid" if "mixed" in mode else "Physical"
            return (fmt, venue, city, state, country, "Hybrid online link provided" if fmt == "Hybrid" else "Not specified")
    return ("Online" if "online" in mode else "Physical", "Not specified", None, None, None, "Not specified")


def _parse_dt(val: Optional[str]) -> Optional[datetime]:
    if not val:
        return None
    try:
        dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None
