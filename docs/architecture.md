# Architecture — Cyber Event Radar

## System Overview

Cyber Event Radar combines a **Python 3.11+ FastAPI** autonomous discovery backend with a **React + Vite + TypeScript + Tailwind CSS** dashboard served through a unified port `3000` entrypoint (`server.ts`).

1. **Collector Layer (`backend/app/collectors/`)**
   - Each platform (`CTFtime`, `Devfolio`, `OWASP`, `Luma`, `Eventbrite`, `Meetup`, `BSides`, `Unstop`, `CommunityCalendars`) subclasses `BaseCollector`.
   - All HTTP requests enforce SSRF validation, 15s timeouts, polite `User-Agent`, and exponential backoff retries.
   - Connector failures never halt sibling collectors; every run records exact `SearchLog` health rows.

2. **Geospatial & Filtering Layer (`backend/app/services/`)**
   - `geolocation.py` implements the Earth-radius (`6371.0 km`) Haversine formula and caches Nominatim geocoding results in `geocode_cache`.
   - `event_filter.py` rejects physical events whose venue coordinates cannot be verified within an enabled location's `search_radius_km`.

3. **AI & Verification Agents (`backend/app/agents/`)**
   - `classification_agent.py` delegates to `groq_service.py` with `<untrusted_event_data>` isolation and `GroqEventAnalysis` Pydantic validation.
   - `verification_agent.py` performs live HTTP accessibility checks, future-date validation, and cancellation/postponement cue scanning.
   - `resource_agent.py` attaches verified official learning resources.

4. **Automation & Delivery (`backend/app/scheduler/`, `email_service.py`)**
   - APScheduler runs `scheduled_daily_job` daily at `08:00` in `Asia/Kolkata` (`max_instances=1`, `coalesce=True`).
   - `email_service.py` renders Sections A–E HTML digests and sends via Gmail API using client-authorized OAuth 2.0 Bearer tokens.
