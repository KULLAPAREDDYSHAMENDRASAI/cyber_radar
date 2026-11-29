"""Eventbrite public directory JSON-LD connector for Chennai, Bengaluru, and Online."""
from datetime import datetime, timezone
from typing import List, Optional

from backend.app.collectors.base_collector import BaseCollector, RawEventCandidate
from backend.app.utils.validators import validate_safe_external_url

_SECURITY_TERMS = (
    "cyber", "security", "hacking", "ethical hacking", "pentest", "infosec",
    "owasp", "forensic", "ctf", "malware", "cloud security", "network security",
    "appsec", "soc", "threat", "bug bounty", "osint",
)


class EventbriteCollector(BaseCollector):
    source_name = "Eventbrite"
    SEARCH_PAGES = [
        ("https://www.eventbrite.com/d/india--chennai/cyber-security/", "Chennai", "Tamil Nadu", "India", "Physical"),
        ("https://www.eventbrite.com/d/india--bengaluru/cyber-security/", "Bengaluru", "Karnataka", "India", "Physical"),
        ("https://www.eventbrite.com/d/online/cyber-security/", None, None, None, "Online"),
    ]

    async def _fetch_events(self) -> List[RawEventCandidate]:
        candidates: List[RawEventCandidate] = []
        seen_urls: set[str] = set()
        any_fetched = False
        last_error: Optional[Exception] = None

        for page_url, default_city, default_state, default_country, default_fmt in self.SEARCH_PAGES:
            try:
                resp = await self.request_with_retry("GET", page_url)
                any_fetched = True
            except Exception as exc:
                last_error = exc
                continue

            for item in self.extract_json_ld_events(resp.text):
                title = (item.get("name") or "").strip()
                desc = self.clean_text(item.get("description") or "")
                if not title:
                    continue
                if not any(term in f"{title} {desc}".lower() for term in _SECURITY_TERMS):
                    continue

                raw_url = (item.get("url") or "").strip()
                ok_url, clean_url = validate_safe_external_url(raw_url)
                if not ok_url or clean_url in seen_urls:
                    continue
                seen_urls.add(clean_url)

                loc = item.get("location") or {}
                city, state, country, venue, fmt = _extract_eb_location(
                    loc, default_city, default_state, default_country, default_fmt
                )

                offers = item.get("offers")
                fee = "Not specified"
                is_free = None
                if isinstance(offers, dict):
                    price = offers.get("price")
                    currency = offers.get("priceCurrency", "")
                    if price in (0, "0", "0.00"):
                        fee = "Free"
                        is_free = True
                    elif price is not None:
                        fee = f"{currency} {price}".strip()
                        is_free = False

                org = item.get("organizer") or {}
                org_name = org.get("name", "Eventbrite Organizer") if isinstance(org, dict) else "Eventbrite Organizer"

                candidates.append(
                    RawEventCandidate(
                        source_event_id=f"eventbrite-{abs(hash(clean_url))}",
                        source_name=self.source_name,
                        source_url=clean_url,
                        event_title=title,
                        organizer=org_name,
                        description=desc or title,
                        start_datetime=_parse_dt(item.get("startDate")),
                        end_datetime=_parse_dt(item.get("endDate")),
                        timezone="Asia/Kolkata" if country == "India" else "UTC",
                        event_format=fmt,
                        venue=venue,
                        online_details="Online participation via Eventbrite event link" if fmt in ("Online", "Hybrid") else "Not specified",
                        city=city,
                        state=state,
                        country=country,
                        official_url=clean_url,
                        registration_url=clean_url,
                        fee=fee,
                        is_free=is_free,
                        category_hint="Cybersecurity Research",
                        event_type_hint="Workshops",
                    )
                )

        if not any_fetched and last_error:
            raise last_error
        return candidates


def _extract_eb_location(loc, d_city, d_state, d_country, d_fmt):
    if isinstance(loc, dict):
        ltype = str(loc.get("@type") or "").lower()
        if "virtual" in ltype:
            return (None, None, None, "Online Event", "Online")
        addr = loc.get("address") or {}
        if isinstance(addr, dict):
            city = addr.get("addressLocality") or d_city
            state = addr.get("addressRegion") or d_state
            country = addr.get("addressCountry") or d_country
            parts = [loc.get("name"), addr.get("streetAddress"), city, state, country]
            venue = ", ".join(str(p) for p in parts if p) or "Not specified"
            return (city, state, country, venue, "Physical" if city else d_fmt)
    return (d_city, d_state, d_country, d_city or "Online Event", d_fmt)


def _parse_dt(val: Optional[str]) -> Optional[datetime]:
    if not val:
        return None
    try:
        dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None
