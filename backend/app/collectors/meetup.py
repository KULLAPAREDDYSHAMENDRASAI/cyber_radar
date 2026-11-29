"""Meetup public directory & chapter iCal/JSON-LD connector for Chennai, Bengaluru, and Online."""
from datetime import datetime, timezone
import re
from typing import List, Optional

from backend.app.collectors.base_collector import BaseCollector, RawEventCandidate
from backend.app.utils.validators import validate_safe_external_url

_SECURITY_TERMS = (
    "cyber", "security", "owasp", "null", "infosec", "hacking", "pentest",
    "ctf", "cloud security", "appsec", "devsecops", "threat", "forensic",
)


class MeetupCollector(BaseCollector):
    source_name = "Meetup"
    PUBLIC_URLS = [
        ("https://www.meetup.com/find/?keywords=cybersecurity&location=in--Chennai", "Chennai", "Tamil Nadu", "India", "Physical"),
        ("https://www.meetup.com/find/?keywords=cybersecurity&location=in--Bengaluru", "Bengaluru", "Karnataka", "India", "Physical"),
        ("https://www.meetup.com/find/?keywords=cybersecurity&eventType=online", None, None, None, "Online"),
    ]
    # Public chapter iCal feeds (permitted standard calendar exports)
    ICS_FEEDS = [
        ("https://www.meetup.com/null-chennai/events/ical/", "Chennai", "Tamil Nadu", "India", "null Chennai Chapter"),
        ("https://www.meetup.com/null-bangalore/events/ical/", "Bengaluru", "Karnataka", "India", "null Bangalore Chapter"),
        ("https://www.meetup.com/owasp-bangalore/events/ical/", "Bengaluru", "Karnataka", "India", "OWASP Bangalore Chapter"),
    ]

    async def _fetch_events(self) -> List[RawEventCandidate]:
        candidates: List[RawEventCandidate] = []
        seen_urls: set[str] = set()
        any_fetched = False
        last_error: Optional[Exception] = None

        # 1. Public Meetup iCal feeds
        for feed_url, city, state, country, org in self.ICS_FEEDS:
            try:
                resp = await self.request_with_retry("GET", feed_url)
                any_fetched = True
                for item in _parse_ics_events(resp.text):
                    ev_url = item.get("url") or feed_url
                    ok_url, clean_url = validate_safe_external_url(ev_url)
                    if not ok_url or clean_url in seen_urls:
                        continue
                    seen_urls.add(clean_url)
                    venue = item.get("location") or f"{city}, {state}, {country}"
                    is_online = "online" in venue.lower() or "zoom" in venue.lower() or "meet.google" in venue.lower()
                    candidates.append(
                        RawEventCandidate(
                            source_event_id=f"meetup-{item.get('uid') or abs(hash(clean_url))}",
                            source_name=self.source_name,
                            source_url=clean_url,
                            event_title=item["summary"],
                            organizer=org,
                            description=self.clean_text(item.get("description") or item["summary"]),
                            start_datetime=item.get("dtstart"),
                            end_datetime=item.get("dtend"),
                            timezone="Asia/Kolkata",
                            event_format="Online" if is_online else "Physical",
                            venue=venue,
                            online_details="Virtual meeting details on Meetup event page" if is_online else "Not specified",
                            city=None if is_online else city,
                            state=None if is_online else state,
                            country=None if is_online else country,
                            official_url=clean_url,
                            registration_url=clean_url,
                            fee="Free",
                            is_free=True,
                            category_hint="Cybersecurity Research",
                            event_type_hint="Community meetups",
                        )
                    )
            except Exception as exc:
                last_error = exc

        # 2. Public Meetup search pages JSON-LD
        for page_url, d_city, d_state, d_country, d_fmt in self.PUBLIC_URLS:
            try:
                resp = await self.request_with_retry("GET", page_url)
                any_fetched = True
                for item in self.extract_json_ld_events(resp.text):
                    title = (item.get("name") or "").strip()
                    desc = self.clean_text(item.get("description") or "")
                    if not title or not any(t in f"{title} {desc}".lower() for t in _SECURITY_TERMS):
                        continue
                    ev_url = (item.get("url") or "").strip()
                    ok_url, clean_url = validate_safe_external_url(ev_url)
                    if not ok_url or clean_url in seen_urls:
                        continue
                    seen_urls.add(clean_url)
                    candidates.append(
                        RawEventCandidate(
                            source_event_id=f"meetup-ld-{abs(hash(clean_url))}",
                            source_name=self.source_name,
                            source_url=clean_url,
                            event_title=title,
                            organizer="Meetup Security Community",
                            description=desc or title,
                            start_datetime=_parse_iso(item.get("startDate")),
                            end_datetime=_parse_iso(item.get("endDate")),
                            timezone="Asia/Kolkata" if d_country == "India" else "UTC",
                            event_format=d_fmt,
                            venue=d_city or "Online via Meetup",
                            online_details="Online participation via Meetup" if d_fmt == "Online" else "Not specified",
                            city=d_city,
                            state=d_state,
                            country=d_country,
                            official_url=clean_url,
                            registration_url=clean_url,
                            category_hint="Cybersecurity Research",
                            event_type_hint="Community meetups",
                        )
                    )
            except Exception as exc:
                last_error = exc

        if not any_fetched and last_error:
            raise last_error
        return candidates


def _parse_ics_events(ics_text: str) -> list[dict]:
    events = []
    blocks = re.split(r"BEGIN:VEVENT", ics_text)
    for block in blocks[1:]:
        end_idx = block.find("END:VEVENT")
        if end_idx != -1:
            block = block[:end_idx]
        # Unfold RFC5545 folded lines
        unfolded = re.sub(r"\r?\n[ \t]", "", block)
        record: dict = {}
        for line in unfolded.splitlines():
            if ":" not in line:
                continue
            key_part, val = line.split(":", 1)
            key = key_part.split(";")[0].upper().strip()
            val = val.replace("\\n", " ").replace("\\,", ",").strip()
            if key == "SUMMARY":
                record["summary"] = val
            elif key == "DESCRIPTION":
                record["description"] = val
            elif key == "LOCATION":
                record["location"] = val
            elif key == "URL":
                record["url"] = val
            elif key == "UID":
                record["uid"] = val
            elif key == "DTSTART":
                record["dtstart"] = _parse_ics_dt(val)
            elif key == "DTEND":
                record["dtend"] = _parse_ics_dt(val)
        if record.get("summary"):
            events.append(record)
    return events


def _parse_ics_dt(val: str) -> Optional[datetime]:
    val = val.strip()
    for fmt in ("%Y%m%dT%H%M%SZ", "%Y%m%dT%H%M%S", "%Y%m%d"):
        try:
            dt = datetime.strptime(val, fmt)
            return dt.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def _parse_iso(val: Optional[str]) -> Optional[datetime]:
    if not val:
        return None
    try:
        dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None
