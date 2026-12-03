# Security Policy

## Confidentiality & Secrets Handling

- Never commit `.env`, `.env.*` (except `.env.example`), `firebase-applet-config.json`, SQLite database files (`*.db`, `*.db-wal`, `*.db-shm`), or log files.
- Admin passcodes (`ADMIN_PASSCODE`) are verified via constant-time comparison or `scrypt` salted hashes (`backend/app/utils/auth.py`) and never returned by API endpoints.
- OAuth tokens for Gmail (`gmail.send` scope) are held strictly in browser memory and never persisted to `localStorage`, `sessionStorage`, or database tables.
- All scraped external event metadata is HTML-sanitized, URL-validated against SSRF schemes/private networks, and isolated inside `<untrusted_event_data>` tags before LLM classification.

## Reporting a Vulnerability

If you discover a security vulnerability, please report it privately through your repository's Security Advisories tab rather than opening a public issue with exploit details.
