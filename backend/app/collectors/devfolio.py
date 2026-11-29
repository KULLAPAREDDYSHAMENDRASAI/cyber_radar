"""Devfolio public hackathon discovery connector."""
from datetime import datetime, timezone
from typing import List, Optional

from backend.app.collectors.base_collector import BaseCollector, RawEventCandidate
from backend.app.utils.validators import validate_safe_external_url

_SECURITY_KEYWORDS = (
    "cyber", "security", "ctf", "hack", "infosec", "pentest", "privacy",
    "zero knowledge", "zk", "cryptography", "forensic", "malware", "appsec",
    "devsecops", "threat", "osint", "blockchain security", "ai safety", "ai security",
)


class DevfolioCollector(BaseCollector):
    source_name = "Devfolio"
    SEARCH_URL = "https://api.devfolio.co/api/search/hackathons"

    async def _fetch_events(self) -> List[RawEventCandidate]:
        payload = {
            "type": "application_open",
            "from": 0,
            "size": 30,
        }
        resp = await self.request_with_retry(
            "POST",
            self.SEARCH_URL,
            json_body=payload,
            headers={"Origin": "https://devfolio.co", "Referer": "https://devfolio.co/"},
        )
        data = resp.json()
        hits = (
            data.get("hits", {}).get("hits", [])
            if isinstance(data.get("hits"), dict)
            else []
        )

        candidates: List[RawEventCandidate] = []
        for hit in hits:
            src = hit.get("_source") or hit
            if not isinstance(src, dict):
                continue
            name = (src.get("name") or "").strip()
            tagline = (src.get("tagline") or "").strip()
            desc = (src.get("desc") or tagline or "").strip()
            themes = " ".join(
                t.get("name", "") for t in (src.get("themes") or []) if isinstance(t, dict)
            )
            combined = f"{name} {tagline} {desc} {themes}".lower()
            if not any(kw in combined for kw in _SECURITY_KEYWORDS):
                continue

            slug = (src.get("slug") or "").strip()
            official_url = f"https://{slug}.devfolio.co/" if slug else "https://devfolio.co/hackathons"
            ok_url, clean_url = validate_safe_external_url(official_url)
            if not ok_url:
                continue

            is_online = bool(src.get("is_online", False))
            city = (src.get("city") or "").strip() or None
            state = (src.get("state") or "").strip() or None
            country = (src.get("country") or "").strip() or None
            location_display = ", ".join(p for p in [city, state, country] if p) or "Not specified"

            if is_online and city:
                event_format = "Hybrid"
            elif is_online:
                event_format = "Online"
            elif city:
                event_format = "Physical"
            else:
                event_format = "Online"

            candidates.append(
                RawEventCandidate(
                    source_event_id=f"devfolio-{src.get('uuid') or slug or name}",
                    source_name=self.source_name,
                    source_url=clean_url,
                    event_title=name,
                    organizer=(src.get("primary_organizer_name") or "Devfolio Hackathon Organizer"),
                    description=self.clean_text(desc or tagline),
                    start_datetime=_parse_dt(src.get("starts_at")),
                    end_datetime=_parse_dt(src.get("ends_at")),
                    timezone="Asia/Kolkata" if (country or "").lower() == "india" else "UTC",
                    event_format=event_format,
                    venue=location_display if event_format != "Online" else "Online via Devfolio",
                    online_details="Online participation supported on Devfolio" if is_online else "Not specified",
                    city=city,
                    state=state,
                    country=country,
                    official_url=clean_url,
                    registration_url=clean_url,
                    registration_deadline=_parse_dt(src.get("reg_ends_at")),
                    fee="Free",
                    is_free=True,
                    category_hint="Cybersecurity Hackathons",
                    event_type_hint="Hackathons",
                    raw_payload={"slug": slug, "themes": themes},
                )
            )
        return candidates


def _parse_dt(val: Optional[str]) -> Optional[datetime]:
    if not val:
        return None
    try:
        dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None
