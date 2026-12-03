# Contributing to Cyber Event Radar

Thank you for contributing to Cyber Event Radar!

## Local Setup

1. Copy `.env.example` to `.env` and populate only local keys (`GROQ_API_KEY`, `ADMIN_PASSCODE`, `SESSION_SECRET`).
2. For Gmail OAuth features, copy `firebase-applet-config.example.json` to `firebase-applet-config.json` (or set `VITE_FIREBASE_*` environment variables in `.env`).
3. Install dependencies:
   ```bash
   npm install
   python3 -m venv .venv
   .venv/bin/pip install -r backend/requirements.txt
   ```
4. Start the development server:
   ```bash
   npm run dev
   ```

## Quality Checks Before Opening a PR

Run all checks locally before committing:

```bash
npm run lint
npm run build
.venv/bin/pytest -v
```

## Confidentiality Rules for Pull Requests

- Do not commit personal email addresses, real passcodes, API keys, `.env` files, `firebase-applet-config.json`, or SQLite database files (`*.db`).
- Use RFC 2606 example domains (`@example.com`, `@example.edu`) and clearly synthetic fixtures in tests and documentation.
