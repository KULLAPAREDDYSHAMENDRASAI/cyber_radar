"""Base collector interface, normalized candidate dataclass, and resilient HTTP client."""
import asyncio
from dataclasses import dataclass, field
from datetime import datetime
import json
import time
from typing import Any, List, Optional

from bs4 import BeautifulSoup
import httpx

from backend.app.utils.logger import get_logger
from backend.app.utils.validators import sanitize_html_text, validate_safe_external_url

logger = get_logger("collectors.base")


@dataclass
class RawEventCandidate:
    source_event_id: str
    source_name: str
    source_url: str
    event_title: str
    official_url: str
    organizer: str = "Not specified"
    description: str = ""
    start_datetime: Optional[datetime] = None
    end_datetime: Optional[datetime] = None
    timezone: str = "UTC"
    event_format: str = "Online"  # Physical, Online, Hybrid
    venue: str = "Not specified"
    online_details: str = "Not specified"
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    registration_url: Optional[str] = None
    registration_deadline: Optional[datetime] = None
    fee: str = "Not specified"
    is_free: Optional[bool] = None
    category_hint: str = "Cybersecurity Research"
    event_type_hint: str = "Conferences"
    raw_payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class CollectorResult:
    source_name: str
    status: str  # success, partial, unavailable, rate_limited, failed
    events: List[RawEventCandidate] = field(default_factory=list)
    error: Optional[str] = None
    duration_ms: int = 0


class BaseCollector:
    """Base class for all permitted cybersecurity event source connectors."""

    source_name: str = "BaseSource"
    default_headers: dict[str, str] = {
        "User-Agent": "CyberEventRadar/1.0 (+https://github.com/cyber-event-radar; respectful-bot)",
        "Accept": "application/json, text/html, application/xhtml+xml, application/xml;q=0.9, */*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }

    def __init__(self, timeout_seconds: float = 15.0, max_retries: int = 2):
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries

    async def collect(self) -> CollectorResult:
        started = time.perf_counter()
        try:
            events = await self._fetch_events()
            elapsed = int((time.perf_counter() - started) * 1000)
            return CollectorResult(
                source_name=self.source_name,
                status="success",
                events=events,
                duration_ms=elapsed,
            )
        except httpx.HTTPStatusError as exc:
            elapsed = int((time.perf_counter() - started) * 1000)
            code = exc.response.status_code
            status = "rate_limited" if code == 429 else "unavailable"
            msg = f"HTTP {code} from {self.source_name}: {exc.request.url}"
            logger.warning(msg)
            return CollectorResult(
                source_name=self.source_name,
                status=status,
                error=msg,
                duration_ms=elapsed,
            )
        except Exception as exc:
            elapsed = int((time.perf_counter() - started) * 1000)
            msg = f"{self.source_name} error: {type(exc).__name__}: {str(exc)[:240]}"
            logger.warning(msg)
            return CollectorResult(
                source_name=self.source_name,
                status="unavailable",
                error=msg,
                duration_ms=elapsed,
            )

    async def _fetch_events(self) -> List[RawEventCandidate]:
        raise NotImplementedError

    async def request_with_retry(
        self,
        method: str,
        url: str,
        *,
        params: Optional[dict] = None,
        json_body: Optional[dict] = None,
        headers: Optional[dict] = None,
    ) -> httpx.Response:
        ok, reason = validate_safe_external_url(url, resolve_dns=False)
        if not ok:
            raise ValueError(f"Unsafe collector URL rejected: {reason}")

        merged_headers = {**self.default_headers, **(headers or {})}
        last_exc: Optional[Exception] = None
        for attempt in range(self.max_retries + 1):
            try:
                async with httpx.AsyncClient(
                    timeout=self.timeout_seconds,
                    follow_redirects=True,
                    headers=merged_headers,
                ) as client:
                    resp = await client.request(
                        method,
                        url,
                        params=params,
                        json=json_body,
                    )
                    if resp.status_code in (429, 502, 503, 504) and attempt < self.max_retries:
                        await asyncio.sleep(1.2 * (attempt + 1))
                        continue
                    resp.raise_for_status()
                    return resp
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    await asyncio.sleep(1.0 * (attempt + 1))
                    continue
                raise
        if last_exc:
            raise last_exc
        raise RuntimeError("Unexpected retry exit")

    @staticmethod
    def extract_json_ld_events(html: str) -> list[dict[str, Any]]:
        """Extract Schema.org Event objects from HTML <script type='application/ld+json'> tags."""
        soup = BeautifulSoup(html, "html.parser")
        events: list[dict[str, Any]] = []
        for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
            raw = script.string or script.get_text() or ""
            if not raw.strip():
                continue
            try:
                data = json.loads(raw)
            except Exception:
                continue
            stack = data if isinstance(data, list) else [data]
            while stack:
                item = stack.pop(0)
                if not isinstance(item, dict):
                    continue
                if "@graph" in item and isinstance(item["@graph"], list):
                    stack.extend(item["@graph"])
                    continue
                item_type = item.get("@type")
                types = item_type if isinstance(item_type, list) else [item_type]
                if any(isinstance(t, str) and "Event" in t for t in types):
                    events.append(item)
        return events

    @staticmethod
    def clean_text(raw: str, max_len: int = 3000) -> str:
        return sanitize_html_text(raw, max_len=max_len)
