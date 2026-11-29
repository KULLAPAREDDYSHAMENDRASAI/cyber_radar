# REST API Reference

Base URL: `/api` (FastAPI interactive Swagger docs available at `/docs`).

## Health & Authentication
- `GET /health` — Backend status, Groq configuration status, and APScheduler state.
- `GET /api/auth/status` — Admin passcode configuration & current session status.
- `POST /api/auth/claim-admin` — Claim initial admin passcode when `ADMIN_PASSCODE` env var is unset.
- `POST /api/auth/login` — Exchange admin passcode for an in-memory HMAC Bearer token.

## Events (Mutations require `Authorization: Bearer <token>`)
- `GET /api/events` — Filterable (`q`, `location`, `max_distance_km`, `category`, `difficulty`, `event_format`, `is_free`, `verification_status`, `registration_status`), sortable (`start_datetime`, `relevance_score`, `distance`, `registration_deadline`), paginated event list.
- `GET /api/events/{event_id}` — Full event details, verification notes, learning resources, and change logs.
- `POST /api/events` — Create & verify an event.
- `PATCH /api/events/{event_id}` — Update event metadata.
- `DELETE /api/events/{event_id}` — Delete an event.

## Discovery & Locations
- `POST /api/search/run` *(Auth required)* — Execute live multi-source discovery pipeline.
- `GET /api/search/history` — Scheduler status and per-source connector logs.
- `GET /api/locations` — List configured physical search cities.
- `POST /api/locations` *(Auth required)* — Geocode and add a city hub.
- `PATCH /api/locations/{location_id}` *(Auth required)* — Update radius or toggle city; recalculates Haversine distances.
- `DELETE /api/locations/{location_id}` *(Auth required)* — Remove custom city.

## Notifications, Settings & Dashboard
- `GET /api/notifications` — Email delivery history.
- `GET /api/notifications/preview` — Rendered HTML digest preview and section counts.
- `POST /api/notifications/test` *(Auth + `X-Gmail-Access-Token` + `confirmed_by_user: true`)* — Send test email via Gmail API.
- `POST /api/notifications/send-digest` *(Auth + `X-Gmail-Access-Token` + `confirmed_by_user: true`)* — Send HTML digest via Gmail API.
- `GET /api/settings` / `PATCH /api/settings` — Read or update user notification & filter preferences.
- `GET /api/dashboard/stats` / `GET /api/dashboard/upcoming` — Dashboard KPIs, category/format distributions, and priority upcoming events.
