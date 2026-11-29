"""CTFtime public API v1 collector for upcoming global & onsite CTF competitions."""
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from backend.app.collectors.base_collector import BaseCollector, RawEventCandidate
from backend.app.utils.validators import validate_safe_external_url


class CTFtimeCollector(BaseCollector):
    source_name = "CTFtime"
    API_URL = "https://ctftime.org/api/v1/events/"

    async def _fetch_events(self) -> List[RawEventCandidate]:
        now = datetime.now(timezone.utc)
        finish = now + timedelta(days=90)
        params = {
            "limit": 35,
            "start": int(now.timestamp()),
            "finish": int(finish.timestamp()),
        }
        resp = await self.request_with_retry("GET", self.API_URL, params=params)
        payload = resp.json()
        if not isinstance(payload, list):
            return []

        candidates: List[RawEventCandidate] = []
        for item in payload:
            title = (item.get("title") or "").strip()
            if not title:
                continue
            ctftime_url = (item.get("ctftime_url") or "").strip()
            official_url = (item.get("url") or ctftime_url).strip()
            ok_url, clean_official = validate_safe_external_url(official_url)
            if not ok_url:
                ok_ctf, clean_ctf = validate_safe_external_url(ctftime_url)
                if not ok_ctf:
                    continue
                clean_official = clean_ctf

            start_dt = _parse_iso(item.get("start"))
            end_dt = _parse_iso(item.get("finish"))
            onsite = bool(item.get("onsite", False))
            location_str = (item.get("location") or "").strip()

            organizers = item.get("organizers") or []
            org_names = [o.get("name", "").strip() for o in organizers if isinstance(o, dict) and o.get("name")]
            organizer = ", ".join(org_names) if org_names else "CTFtime Listed Organizer"

            event_format = "Physical" if onsite and location_str else "Online"
            venue = location_str if onsite and location_str else "Online / Remote CTF Platform"
            online_details = (
                f"Remote online CTF ({item.get('format', 'Jeopardy')}) via {clean_official}"
                if not onsite
                else f"On-site CTF at {location_str}"
            )
            desc = self.clean_text(item.get("description") or "")
            if not desc:
                desc = f"{title} ({item.get('format', 'Jeopardy')} CTF) organized by {organizer}."

            restrictions = (item.get("restrictions") or "Open").strip()
            weight = item.get("weight", 0)
            desc_enriched = f"{desc} | Format: {item.get('format', 'Jeopardy')} | Restrictions: {restrictions} | CTFtime Weight: {weight}"

            candidates.append(
                RawEventCandidate(
                    source_event_id=f"ctftime-{item.get('id')}",
                    source_name=self.source_name,
                    source_url=ctftime_url or clean_official,
                    event_title=title,
                    organizer=organizer,
                    description=desc_enriched,
                    start_datetime=start_dt,
                    end_datetime=end_dt,
                    timezone="UTC",
                    event_format=event_format,
                    venue=venue,
                    online_details=online_details,
                    city=location_str if onsite else None,
                    official_url=clean_official,
                    registration_url=ctftime_url or clean_official,
                    fee="Free",
                    is_free=True,
                    category_hint="Capture The Flag competitions",
                    event_type_hint="CTF competitions",
                    raw_payload={
                        "ctftime_id": item.get("id"),
                        "weight": weight,
                        "format": item.get("format"),
                        "restrictions": restrictions,
                    },
                )
            )
        return candidates


def _parse_iso(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None
