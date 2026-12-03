# Installation & Deployment Guide

## Local Development

1. **Prerequisites**
   - Node.js 20+ and npm
   - Python 3.11+

2. **Install Dependencies**
   ```bash
   npm install
   python3 -m venv .venv
   .venv/bin/pip install -r backend/requirements.txt
   ```

3. **Environment Variables**
   Copy `.env.example` to `.env` and configure:
   - `GROQ_API_KEY`: Your Groq API key for AI classification.
   - `GROQ_MODEL`: Default `llama-3.3-70b-versatile`.
   - `ADMIN_PASSCODE`: Server-side passcode protecting discovery runs and settings updates (if unset, claim one on first visit in the UI).
   - `DATABASE_URL`: SQLite file path (default `sqlite:///./data/cyber_radar.db`).
   - `APP_TIMEZONE`: `Asia/Kolkata`.

4. **Run**
   ```bash
   npm run dev
   ```
   Open `http://localhost:3000`.

## Production Deployment (Render / Railway / Docker)

### 1. Push to GitHub
```bash
git init
git add .
git commit -m "Initial release: Cyber Event Radar"
git branch -M main
git remote add origin https://github.com/<your-username>/cyber-event-radar.git
git push -u origin main
```

### 2. Deploy via Render (`render.yaml`) or Railway (`railway.toml`)
- Both `render.yaml` and `railway.toml` build the included `Dockerfile` (Node 22 + Python 3.11 + `.venv` + `npm run build`).
- Mount a persistent volume at `/app/data` and set `DATABASE_URL=sqlite:////app/data/cyber_radar.db` so discovered events, location settings, and notification logs persist across deploys.
- Run with a single web worker process so APScheduler executes the daily `08:00 AM IST` (`Asia/Kolkata`) job once per cycle.
- Configure platform secrets:
  - `GROQ_API_KEY`: Your Groq API key
  - `ADMIN_PASSCODE`: Server-side admin passcode
  - `SESSION_SECRET`: Random HMAC secret for admin tokens across restarts
  - `APP_URL`: Public HTTPS deployment URL (CORS also auto-allows `RENDER_EXTERNAL_URL` and `RAILWAY_PUBLIC_DOMAIN`)

### 3. Authorized Domain for Gmail OAuth
- Copy `firebase-applet-config.example.json` to `firebase-applet-config.json` (or configure `VITE_FIREBASE_*` environment variables) with your own Firebase/Google Cloud OAuth client credentials.
- After your production URL is live, add the deployed hostname (e.g., `your-app.example.com`) under **Firebase Console -> Authentication -> Settings -> Authorized domains** so browser-based Google Sign-In (`gmail.send` scope) works on the deployed domain.


