# Cyber Event Radar

**Discover. Verify. Participate.**

Cyber Event Radar is an autonomous AI-powered cybersecurity event discovery, verification, geospatial filtering, and personalized Gmail digest platform built for cybersecurity students.

## Core Capabilities

- **Autonomous Multi-Source Discovery**: Modular connectors for CTFtime, Devfolio, OWASP, Luma, Eventbrite, Meetup, BSides, Unstop, and public community calendars (`backend/app/collectors/`).
- **Geospatial Radius Filtering**: Haversine straight-line distance computation (`backend/app/services/geolocation.py`) around **Chennai, Tamil Nadu** and **Bengaluru, Karnataka** (200 km default, configurable), plus Nominatim geocoding with SQLite caching.
- **Global Online Discovery**: Verified remote CTFs, webinars, virtual hackathons, and hybrid conferences with timezone conversion (`Asia/Kolkata`).
- **Groq AI Classification & Structured Validation**: Integrates Groq API (`GROQ_MODEL`, default `llama-3.3-70b-versatile`) with prompt-injection boundary wrappers and strict Pydantic validation (`GroqEventAnalysis`), plus a transparent deterministic fallback when `GROQ_API_KEY` is unset.
- **Event Verification & Deduplication**: Live HTTP reachability checks, cancellation/postponement detection, canonical URL & fuzzy title deduplication, and significant change logging.
- **Learning Resource Recommendations**: Tailored links to verified official platforms (TryHackMe, Hack The Box, PortSwigger Web Security Academy, OWASP, CTFtime, picoCTF, Wireshark, Nmap, Autopsy, AWS Security, Microsoft Learn, REMnux).
- **Gmail OAuth 2.0 HTML Digests & Daily Scheduler**: APScheduler daily run at **08:00 AM IST** (`Asia/Kolkata`) with responsive Sections A–E HTML email digests sent via Gmail API (`gmail.send` scope) with explicit user confirmation.

## Quick Start

```bash
# 1. Install Node dependencies
npm install

# 2. Create Python 3.11+ virtualenv and install backend dependencies
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt

# 3. Configure environment variables & optional Gmail OAuth client template
cp .env.example .env
cp firebase-applet-config.example.json firebase-applet-config.json  # or set VITE_FIREBASE_* in .env

# 4. Run full-stack application (Express + FastAPI + Vite on port 3000)
npm run dev

# 5. Build and run production bundle locally
npm run build
npm start

# 6. Run backend test suite
.venv/bin/pytest -v
```

## Deployment & Contributing

Includes production configurations for **Docker** (`Dockerfile`), **Render** (`render.yaml`), and **Railway** (`railway.toml`). See `docs/architecture.md`, `docs/installation.md`, `docs/api.md`, `CONTRIBUTING.md`, and `SECURITY.md` for details.

Licensed under the **Apache License 2.0** (`LICENSE`).


