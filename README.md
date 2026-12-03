# Cyber Event Radar

**Discover. Verify. Participate.**

Cyber Event Radar is an open-source, AI-powered cybersecurity event discovery, verification, geospatial filtering, and Gmail digest platform built to help cybersecurity students and practitioners find upcoming CTFs, conferences, workshops, hackathons, meetups, and webinars.

---

## Key Features

- **Multi-Source Autonomous Discovery**: Collects live events from modular connectors for CTFtime, Devfolio, OWASP, Luma, Eventbrite, Meetup, BSides, Unstop, and public community calendars (`backend/app/collectors/`).
- **Geospatial Radius Filtering**: Calculates straight-line great-circle distances using the **Haversine formula** around configured city hubs (defaults: **Chennai** and **Bengaluru** within **200 km**, customizable from the dashboard) with cached OpenStreetMap Nominatim geocoding.
- **Global Online Events**: Captures verified remote CTFs, virtual hackathons, workshops, and webinars with automatic timezone conversion (`Asia/Kolkata` by default).
- **Groq AI Classification & Fallback**: Uses the Groq API (`GROQ_MODEL`, with automatic fallback across accessible chat models on your API key and a deterministic rule-based classifier if `GROQ_API_KEY` is unset) with prompt-injection boundaries (`<untrusted_event_data>`) and Pydantic JSON validation.
- **Live Verification & Change Tracking**: Checks registration/event URL reachability, detects cancelled/postponed cues, deduplicates across sources, and logs updates.
- **Interactive Dashboard & Event Explorer**: Clickable category/format breakdowns on Overview, radar map visualization for nearby hubs, search/sort/filter Explorer, and tailored official preparation resources (OWASP, TryHackMe, PortSwigger, picoCTF, CTFtime, AWS Security, Microsoft Learn, REMnux, etc.).
- **Gmail OAuth 2.0 Digests & Daily Scheduler**: APScheduler runs daily discovery at **08:00 AM IST** (`Asia/Kolkata`) and renders responsive Sections A–E HTML email digests delivered via Gmail API (`gmail.send` scope) after explicit user confirmation.

---

## Architecture Overview

| Layer | Technology | Role |
| --- | --- | --- |
| **Web Entrypoint & Proxy** | Express + Node.js 22 (`server.ts`) | Serves React/Vite frontend on port `3000` and supervises/proxies `/api`, `/health`, `/docs`, `/openapi.json` to FastAPI on port `8081` |
| **Backend API & Agents** | Python 3.11+, FastAPI, SQLAlchemy, APScheduler | Event discovery, geolocation, Groq AI classification, verification, SQLite persistence, and scheduled jobs |
| **Frontend Dashboard** | React 19, Vite, TypeScript, Tailwind CSS, Recharts | 8-tab intelligence dashboard, interactive charts/radar map, admin passcode auth, and Google Sign-In |
| **Database** | SQLite (WAL mode) | Stores events, locations, geocode cache, search health logs, user preferences, and notification history |

---

## Local Setup & Running

### 1. Prerequisites

- **Node.js 20+** (Node 22 recommended) and `npm`
- **Python 3.11+**

### 2. Install Dependencies

```bash
git clone <your-repository-url>
cd cyber-event-radar

# Frontend & Express proxy dependencies
npm install

# Python backend virtual environment
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
```

### 3. Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` with your local values (never commit `.env` to Git):

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `GROQ_API_KEY` | Recommended | _(empty)_ | Enables Groq LLM classification; falls back to deterministic rules if unset |
| `GROQ_MODEL` | No | `llama-3.3-70b-versatile` | Preferred Groq chat model (auto-discovers accessible models on 404/access limits) |
| `ADMIN_PASSCODE` | Recommended | _(empty)_ | Protects discovery runs, location changes, settings, and email triggers; if unset, you can claim an initial passcode in the UI |
| `SESSION_SECRET` | Recommended | _(random)_ | HMAC secret for admin session tokens across restarts |
| `DATABASE_URL` | No | `sqlite:///./data/cyber_radar.db` | SQLite database path |
| `APP_TIMEZONE` | No | `Asia/Kolkata` | Scheduler & default display timezone |
| `DEFAULT_RADIUS_KM` | No | `200` | Default physical search radius in kilometres |
| `APP_URL` | Production | `http://localhost:3000` | Public HTTPS URL added to CORS `ALLOWED_ORIGINS` |

#### Optional: Gmail OAuth Setup (for sending email digests)

To enable **Sign in with Google** (`gmail.send` scope):
1. Create or select a Firebase / Google Cloud project with **Firebase Authentication (Google provider)** and the **Gmail API** enabled.
2. Either:
   - Copy the template and fill in your own Firebase web client config:
     ```bash
     cp firebase-applet-config.example.json firebase-applet-config.json
     ```
   - **Or** populate the `VITE_FIREBASE_*` variables in `.env`.
3. Add `localhost` (and your deployed domain in production) to **Firebase Console → Authentication → Settings → Authorized domains**.

### 4. Start Development Server

```bash
npm run dev
```

Open `http://localhost:3000`.

### 5. Run Verification Checks

```bash
# TypeScript typecheck
npm run lint

# Production frontend build
npm run build

# Backend unit & integration tests
.venv/bin/pytest -v backend/tests/test_cyber_radar.py
```

---

## How to Use the Application

1. **Unlock Admin Actions**
   - Click **Set Admin Passcode** (first run when `ADMIN_PASSCODE` is unset) or **Admin Sign In** in the bottom-left sidebar, or sign in with Google in **Notification Centre**.
2. **Run Live Discovery**
   - Click **Run Live Discovery** in the top header. The backend queries all 9 collectors, filters physical events within configured city radii and verified online events, classifies them with Groq AI, checks live registration URLs, and saves results to SQLite.
3. **Explore Overview & Interactive Categories**
   - In **Overview**, review KPI counts, click any **Event Category** (for example, *AI Security* or *Capture The Flag competitions*) or **Event Format** (*Online*, *Physical*, *Hybrid*) to list matching events inline right below, or click **Open in Event Explorer →** for full multi-filter search and sorting.
   - Click any event row to open the **Event Details** drawer with AI summary, student value, prerequisites, official registration link, verification notes, and preparation resources.
4. **Filter Nearby & Online Opportunities**
   - **Nearby Events**: View the geospatial radar map and events within radius of **Chennai**, **Bengaluru**, or custom cities added in **Location Settings**.
   - **Global Online**: Browse remote competitions, workshops, and webinars converted to your configured timezone.
   - **Location Settings**: Add new cities or adjust the search radius (km) and recalculate distances across all events.
5. **Configure Preferences & Send Gmail Digests**
   - **Preferences**: Set your recipient email, delivery frequency, schedule time (default `08:00`), timezone (`Asia/Kolkata`), free-only toggle, and preferred categories/difficulties.
   - **Notification Centre**: Sign in with Google, preview the rendered HTML digest (Sections A–E), and click **Send Test Email** or **Send Digest Now** (an explicit confirmation dialog is required before every send).
   - **Agent Activity**: Inspect APScheduler next run time and per-source collector diagnostics.

---

## Deploying to Production

This repository includes ready-to-use deployment configurations for **Docker**, **Render**, and **Railway**.

> **Important Deployment Notes**
> - **Persistent storage**: Always mount a persistent volume at `/app/data` and set `DATABASE_URL=sqlite:////app/data/cyber_radar.db` so events, locations, and notification history survive restarts/redeploys.
> - **Single worker instance**: Run **1 instance / 1 worker** so APScheduler does not trigger duplicate daily `08:00 AM IST` discovery jobs.
> - **Production start**: Run `npm run build` followed by `npm start` (`NODE_ENV=production node server.ts` on Node 22+).

### Option A: Deploy on Render (`render.yaml`)

1. Push your repository to GitHub (`.gitignore` automatically excludes `.env*`, `firebase-applet-config.json`, `.venv/`, `node_modules/`, and `*.db*`).
2. In the Render dashboard, click **New → Blueprint** and select your GitHub repository. Render reads `render.yaml` automatically (`docker` runtime + 1 GB persistent disk mounted at `/app/data`).
3. Set the required environment secrets in Render:
   - `GROQ_API_KEY`
   - `ADMIN_PASSCODE`
   - `APP_URL` (your `https://<service>.onrender.com` URL; `RENDER_EXTERNAL_URL` is also auto-allowed)
   - Optional `VITE_FIREBASE_*` build/runtime environment variables if using Gmail OAuth.
4. Once live, add your Render hostname to **Firebase Console → Authentication → Settings → Authorized domains**.

### Option B: Deploy on Railway (`railway.toml`)

1. Push your repository to GitHub.
2. Create a new Railway project from your GitHub repo (`railway.toml` builds `Dockerfile` and uses `/health` for healthchecks).
3. Attach a Railway **Volume** mounted at `/app/data`.
4. Add environment variables in Railway:
   - `NODE_ENV=production`
   - `PORT=3000`
   - `DATABASE_URL=sqlite:////app/data/cyber_radar.db`
   - `APP_TIMEZONE=Asia/Kolkata`
   - `DEFAULT_RADIUS_KM=200`
   - `GROQ_API_KEY`
   - `ADMIN_PASSCODE`
   - `SESSION_SECRET`
   - `APP_URL` (`RAILWAY_PUBLIC_DOMAIN` is also auto-allowed for CORS)
5. Add your Railway domain to **Firebase Console → Authentication → Settings → Authorized domains**.

### Option C: Self-Hosted Docker

```bash
docker build -t cyber-event-radar .

docker run -d \
  --name cyber-event-radar \
  -p 3000:3000 \
  -v cyber_radar_data:/app/data \
  -e DATABASE_URL="sqlite:////app/data/cyber_radar.db" \
  -e GROQ_API_KEY="your_groq_api_key" \
  -e ADMIN_PASSCODE="your_strong_passcode" \
  -e SESSION_SECRET="your_random_hmac_secret" \
  -e APP_URL="https://your-domain.example.com" \
  cyber-event-radar
```

Verify the running service at `http://localhost:3000/health`.

---

## Additional Documentation

- `docs/architecture.md` — Detailed backend, collector, verification, and agent pipeline architecture
- `docs/installation.md` — Step-by-step installation and deployment checklist
- `docs/api.md` — REST API endpoints and authentication requirements
- `CONTRIBUTING.md` — Contributor workflow and confidentiality rules
- `SECURITY.md` — Security architecture and vulnerability disclosure

## License

Licensed under the **Apache License 2.0**. See `LICENSE` for details.
