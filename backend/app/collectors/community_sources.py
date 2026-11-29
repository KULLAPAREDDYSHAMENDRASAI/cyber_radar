"""Modular community, university, and industry cybersecurity event connectors."""
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import re
from typing import List, Optional
from urllib.parse import urljoin
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup

from backend.app.collectors.base_collector import BaseCollector, RawEventCandidate
from backend.app.utils.validators import validate_safe_external_url

_SECURITY_TERMS = (
    "cyber", "security", "owasp", "bsides", "ctf", "hacking", "infosec",
    "appsec", "devsecops", "cloud", "forensic", "malware", "threat", "red team",
    "blue team", "bug bounty", "vulnerability", "zero trust", "pentest", "osint",
)


class OWASPCollector(BaseCollector):
    source_name = "OWASP"
    EVENTS_URL = "https://owasp.org/events/"

    async def _fetch_events(self) -> List[RawEventCandidate]:
        resp = await self.request_with_retry("GET", self.EVENTS_URL)
        candidates: List[RawEventCandidate] = []
        seen: set[str] = set()

        for item in self.extract_json_ld_events(resp.text):
            title = (item.get("name") or "").strip()
            ev_url = (item.get("url") or self.EVENTS_URL).strip()
            ok, clean_url = validate_safe_external_url(ev_url)
            if not title or not ok or clean_url in seen:
                continue
            seen.add(clean_url)
            candidates.append(
                RawEventCandidate(
                    source_event_id=f"owasp-{abs(hash(clean_url))}",
                    source_name=self.source_name,
                    source_url=self.EVENTS_URL,
                    event_title=title,
                    organizer="OWASP Foundation",
                    description=self.clean_text(item.get("description") or title),
                    start_datetime=_parse_iso(item.get("startDate")),
                    end_datetime=_parse_iso(item.get("endDate")),
                    timezone="UTC",
                    event_format="Online" if "virtual" in str(item.get("eventAttendanceMode", "")).lower() else "Hybrid",
                    venue="OWASP Global / Chapter Event",
                    online_details="Check official OWASP event page for virtual/in-person details",
                    official_url=clean_url,
                    registration_url=clean_url,
                    category_hint="Application Security",
                    event_type_hint="Conferences",
                )
            )

        # Also parse OWASP event cards/links on /events/
        soup = BeautifulSoup(resp.text, "html.parser")
        for link in soup.select("a[href]"):
            href = (link.get("href") or "").strip()
            text = self.clean_text(link.get_text(" ", strip=True), max_len=160)
            if not text or len(text) < 8:
                continue
            if not any(k in text.lower() for k in ("appsec", "owasp", "global", "summit", "security", "lascon", "chapter")):
                continue
            full_url = urljoin(self.EVENTS_URL, href)
            if full_url == self.EVENTS_URL or full_url in seen:
                continue
            ok, clean_url = validate_safe_external_url(full_url)
            if not ok or "owasp.org" not in clean_url and "eventbrite" not in clean_url:
                continue
            if any(skip in clean_url.lower() for skip in ("/donate", "/membership", "/about", "/projects", "/chapters")):
                continue
            seen.add(clean_url)
            candidates.append(
                RawEventCandidate(
                    source_event_id=f"owasp-link-{abs(hash(clean_url))}",
                    source_name=self.source_name,
                    source_url=self.EVENTS_URL,
                    event_title=text,
                    organizer="OWASP Foundation",
                    description=f"Official OWASP event listing: {text}",
                    timezone="UTC",
                    event_format="Hybrid",
                    venue="See official OWASP page",
                    online_details="See official OWASP page for remote attendance details",
                    official_url=clean_url,
                    registration_url=clean_url,
                    category_hint="Web Application Security",
                    event_type_hint="Conferences",
                )
            )
            if len(candidates) >= 15:
                break
        return candidates


class BSidesCollector(BaseCollector):
    source_name = "BSides"
    URLS = ["https://bsides.org/", "https://securitybsides.com/w/page/12194156/FrontPage"]

    async def _fetch_events(self) -> List[RawEventCandidate]:
        candidates: List[RawEventCandidate] = []
        seen: set[str] = set()
        any_ok = False
        last_exc: Optional[Exception] = None

        for page_url in self.URLS:
            try:
                resp = await self.request_with_retry("GET", page_url)
                any_ok = True
            except Exception as exc:
                last_exc = exc
                continue

            for item in self.extract_json_ld_events(resp.text):
                title = (item.get("name") or "").strip()
                ev_url = (item.get("url") or page_url).strip()
                ok, clean_url = validate_safe_external_url(ev_url)
                if not title or not ok or clean_url in seen:
                    continue
                seen.add(clean_url)
                candidates.append(
                    RawEventCandidate(
                        source_event_id=f"bsides-{abs(hash(clean_url))}",
                        source_name=self.source_name,
                        source_url=page_url,
                        event_title=title,
                        organizer="Security BSides Community",
                        description=self.clean_text(item.get("description") or title),
                        start_datetime=_parse_iso(item.get("startDate")),
                        end_datetime=_parse_iso(item.get("endDate")),
                        timezone="UTC",
                        event_format="Physical",
                        venue="See official BSides page",
                        official_url=clean_url,
                        registration_url=clean_url,
                        category_hint="Cybersecurity Research",
                        event_type_hint="Conferences",
                    )
                )

            soup = BeautifulSoup(resp.text, "html.parser")
            for a in soup.select("a[href]"):
                text = self.clean_text(a.get_text(" ", strip=True), max_len=140)
                if "bsides" not in text.lower() or len(text) < 8:
                    continue
                # Focus on Chennai, Bengaluru, India, or major upcoming BSides
                if not any(city in text.lower() for city in ("chennai", "bangalore", "bengaluru", "india", "2026", "2027")):
                    continue
                full_url = urljoin(page_url, (a.get("href") or "").strip())
                ok, clean_url = validate_safe_external_url(full_url)
                if not ok or clean_url in seen:
                    continue
                seen.add(clean_url)
                city = "Chennai" if "chennai" in text.lower() else ("Bengaluru" if "bangalore" in text.lower() or "bengaluru" in text.lower() else None)
                candidates.append(
                    RawEventCandidate(
                        source_event_id=f"bsides-{abs(hash(clean_url))}",
                        source_name=self.source_name,
                        source_url=page_url,
                        event_title=text,
                        organizer="Security BSides Community",
                        description=f"BSides community cybersecurity conference: {text}",
                        timezone="Asia/Kolkata" if city else "UTC",
                        event_format="Physical" if city else "Hybrid",
                        venue=f"{city}, India" if city else "See official BSides page",
                        city=city,
                        country="India" if city else None,
                        official_url=clean_url,
                        registration_url=clean_url,
                        category_hint="Cybersecurity Research",
                        event_type_hint="Conferences",
                    )
                )
        if not any_ok and last_exc:
            raise last_exc
        return candidates


class UnstopCollector(BaseCollector):
    source_name = "Unstop"
    API_URL = "https://unstop.com/api/public/competition/search-new"

    async def _fetch_events(self) -> List[RawEventCandidate]:
        params = {
            "opportunity": "hackathons",
            "searchTerm": "cybersecurity",
            "per_page": 20,
            "oppstatus": "open",
        }
        resp = await self.request_with_retry("GET", self.API_URL, params=params)
        payload = resp.json()
        rows = payload.get("data", {}).get("data", []) if isinstance(payload.get("data"), dict) else []
        candidates: List[RawEventCandidate] = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            title = (row.get("title") or "").strip()
            seo_url = (row.get("seo_url") or "").strip()
            full_url = f"https://unstop.com/{seo_url.lstrip('/')}" if seo_url else "https://unstop.com/hackathons"
            ok, clean_url = validate_safe_external_url(full_url)
            if not title or not ok:
                continue
            region = (row.get("region") or "online").lower()
            is_online = "online" in region
            org = row.get("organisation", {}).get("name") if isinstance(row.get("organisation"), dict) else "Unstop Organizer"
            candidates.append(
                RawEventCandidate(
                    source_event_id=f"unstop-{row.get('id') or abs(hash(clean_url))}",
                    source_name=self.source_name,
                    source_url=clean_url,
                    event_title=title,
                    organizer=org or "Unstop Organizer",
                    description=self.clean_text(row.get("details") or title),
                    start_datetime=_parse_iso(row.get("start_date")),
                    end_datetime=_parse_iso(row.get("end_date")),
                    timezone="Asia/Kolkata",
                    event_format="Online" if is_online else "Hybrid",
                    venue="Online via Unstop" if is_online else "India (see Unstop listing)",
                    online_details="Online competition hosted on Unstop" if is_online else "Check Unstop page for mode",
                    country="India",
                    official_url=clean_url,
                    registration_url=clean_url,
                    registration_deadline=_parse_iso(row.get("end_date")),
                    fee="Free" if row.get("isPaid") is False else "Not specified",
                    is_free=True if row.get("isPaid") is False else None,
                    category_hint="Cybersecurity Hackathons",
                    event_type_hint="Online competitions" if is_online else "Hackathons",
                )
            )
        return candidates


class CommunityCalendarsCollector(BaseCollector):
    """Collects from Hack The Date, InfoSec Bharat, Security Unscripted, and SANS Webcasts."""
    source_name = "CommunityCalendars"

    FEEDS = [
        ("Hack The Date", "https://hackthedate.com/", "html"),
        ("InfoSec Bharat", "https://infosecbharat.com/", "html"),
        ("Security Unscripted", "https://www.securityunscripted.com/events", "html"),
        ("SANS Webcasts", "https://www.sans.org/webcasts/upcoming/", "html"),
    ]

    async def _fetch_events(self) -> List[RawEventCandidate]:
        candidates: List[RawEventCandidate] = []
        seen: set[str] = set()
        any_ok = False
        errors: list[str] = []

        for label, url, _kind in self.FEEDS:
            try:
                resp = await self.request_with_retry("GET", url)
                any_ok = True
            except Exception as exc:
                errors.append(f"{label}: {str(exc)[:100]}")
                continue

            # 1. JSON-LD events
            for item in self.extract_json_ld_events(resp.text):
                title = (item.get("name") or "").strip()
                ev_url = (item.get("url") or url).strip()
                ok, clean_url = validate_safe_external_url(ev_url)
                if not title or not ok or clean_url in seen:
                    continue
                seen.add(clean_url)
                mode = str(item.get("eventAttendanceMode") or "").lower()
                is_online = "online" in mode or "sans.org/webcasts" in url
                candidates.append(
                    RawEventCandidate(
                        source_event_id=f"comm-{abs(hash(clean_url + title))}",
                        source_name=label,
                        source_url=url,
                        event_title=title,
                        organizer=label,
                        description=self.clean_text(item.get("description") or title),
                        start_datetime=_parse_iso(item.get("startDate")),
                        end_datetime=_parse_iso(item.get("endDate")),
                        timezone="Asia/Kolkata" if "bharat" in label.lower() else "UTC",
                        event_format="Online" if is_online else "Physical",
                        venue="Online Webinar" if is_online else "See event listing",
                        online_details="Live online webcast" if is_online else "Not specified",
                        official_url=clean_url,
                        registration_url=clean_url,
                        fee="Free" if "sans" in label.lower() else "Not specified",
                        is_free=True if "sans" in label.lower() else None,
                        category_hint="Cybersecurity Research",
                        event_type_hint="Webinars" if is_online else "Conferences",
                    )
                )

            # 2. RSS/Atom if XML
            if "<rss" in resp.text[:500].lower() or "<feed" in resp.text[:500].lower():
                candidates.extend(_parse_rss_items(resp.text, label, url, seen))

        if not any_ok and errors:
            raise RuntimeError("; ".join(errors))
        return candidates


def _parse_rss_items(xml_text: str, label: str, feed_url: str, seen: set[str]) -> List[RawEventCandidate]:
    out: List[RawEventCandidate] = []
    try:
        root = ET.fromstring(xml_text)
    except Exception:
        return out
    for item in root.findall(".//item")[:15]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        desc = (item.findtext("description") or "").strip()
        pub = (item.findtext("pubDate") or "").strip()
        ok, clean_url = validate_safe_external_url(link)
        if not title or not ok or clean_url in seen:
            continue
        if not any(t in f"{title} {desc}".lower() for t in _SECURITY_TERMS):
            continue
        seen.add(clean_url)
        dt = None
        if pub:
            try:
                dt = parsedate_to_datetime(pub)
            except Exception:
                dt = None
        out.append(
            RawEventCandidate(
                source_event_id=f"rss-{abs(hash(clean_url))}",
                source_name=label,
                source_url=feed_url,
                event_title=title,
                organizer=label,
                description=BaseCollector.clean_text(desc or title),
                start_datetime=dt,
                timezone="UTC",
                event_format="Online",
                venue="Online Event",
                online_details="See official RSS event link",
                official_url=clean_url,
                registration_url=clean_url,
                category_hint="Cybersecurity Research",
                event_type_hint="Webinars",
            )
        )
    return out


def _parse_iso(val: Optional[str]) -> Optional[datetime]:
    if not val:
        return None
    try:
        dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def get_all_collectors() -> list[BaseCollector]:
    from backend.app.collectors.ctftime import CTFtimeCollector
    from backend.app.collectors.devfolio import DevfolioCollector
    from backend.app.collectors.eventbrite import EventbriteCollector
    from backend.app.collectors.luma import LumaCollector
    from backend.app.collectors.meetup import MeetupCollector

    return [
        CTFtimeCollector(),
        DevfolioCollector(),
        OWASPCollector(),
        LumaCollector(),
        EventbriteCollector(),
        MeetupCollector(),
        BSidesCollector(),
        UnstopCollector(),
        CommunityCalendarsCollector(),
    ]
