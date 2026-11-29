"""Server-side authentication and session token verification."""
import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Optional

import httpx
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.database import get_db
from backend.app.models.user import AdminCredential


def _scrypt_hash(passcode: str, salt_hex: str) -> str:
    derived = hashlib.scrypt(
        passcode.encode("utf-8"),
        salt=bytes.fromhex(salt_hex),
        n=16384,
        r=8,
        p=1,
        dklen=32,
    )
    return derived.hex()


def create_session_token(subject: str, ttl_seconds: int = 86400 * 7) -> str:
    payload = {
        "sub": subject,
        "exp": int(time.time()) + ttl_seconds,
        "iat": int(time.time()),
    }
    payload_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode("utf-8")).decode("ascii").rstrip("=")
    sig = hmac.new(
        settings.SESSION_SECRET.encode("utf-8"),
        payload_b64.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    return f"{payload_b64}.{sig}"


def verify_session_token(token: str) -> Optional[dict]:
    try:
        parts = token.split(".")
        if len(parts) != 2:
            return None
        payload_b64, sig = parts
        expected_sig = hmac.new(
            settings.SESSION_SECRET.encode("utf-8"),
            payload_b64.encode("ascii"),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(sig, expected_sig):
            return None
        padding = "=" * (-len(payload_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(payload_b64 + padding).decode("utf-8"))
        if payload.get("exp", 0) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


def verify_admin_passcode(passcode: str, db: Session) -> bool:
    """Verify against ADMIN_PASSCODE env var (takes precedence) or claimed DB hash."""
    if not passcode:
        return False
    if settings.ADMIN_PASSCODE:
        return hmac.compare_digest(passcode, settings.ADMIN_PASSCODE)
    cred = db.query(AdminCredential).first()
    if not cred:
        return False
    candidate_hash = _scrypt_hash(passcode, cred.salt)
    return hmac.compare_digest(candidate_hash, cred.passcode_hash)


def claim_first_run_passcode(passcode: str, email: Optional[str], db: Session) -> bool:
    """Atomically claim initial admin passcode if ADMIN_PASSCODE env is unset and none claimed yet."""
    if settings.ADMIN_PASSCODE:
        return False
    existing = db.query(AdminCredential).first()
    if existing:
        return False
    salt_hex = secrets.token_hex(16)
    passcode_hash = _scrypt_hash(passcode, salt_hex)
    db.add(
        AdminCredential(
            passcode_hash=passcode_hash,
            salt=salt_hex,
            claimed_by_email=email,
        )
    )
    db.commit()
    return True


async def verify_google_access_token(access_token: str) -> Optional[dict]:
    """Verify Google OAuth access token via Google tokeninfo endpoint."""
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(
                "https://www.googleapis.com/oauth2/v3/tokeninfo",
                params={"access_token": access_token},
            )
            if resp.status_code == 200:
                return resp.json()
    except Exception:
        return None
    return None


def is_valid_google_token_info(google_info: Optional[dict]) -> Optional[str]:
    """Validate Google tokeninfo payload via verified email or authorized Gmail scope."""
    if not google_info:
        return None
    if google_info.get("email_verified") in (True, "true"):
        return str(google_info.get("email", "google-user"))
    scopes = set(str(google_info.get("scope", "")).split())
    try:
        expires_in = int(google_info.get("expires_in", 0) or 0)
    except (TypeError, ValueError):
        expires_in = 0
    if "https://www.googleapis.com/auth/gmail.send" in scopes and expires_in > 0:
        return str(google_info.get("email") or google_info.get("sub") or "google-gmail-user")
    return None


def get_auth_state(db: Session) -> dict:
    has_env_passcode = bool(settings.ADMIN_PASSCODE)
    has_db_cred = db.query(AdminCredential).first() is not None
    return {
        "admin_configured": has_env_passcode or has_db_cred,
        "requires_claim": not (has_env_passcode or has_db_cred),
        "env_passcode_active": has_env_passcode,
    }


async def require_authenticated_admin(
    authorization: Optional[str] = Header(default=None),
    x_admin_passcode: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> str:
    """Enforce server-side authentication for administrative/mutating routes."""
    if x_admin_passcode and verify_admin_passcode(x_admin_passcode, db):
        return "admin:passcode"

    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
        session_payload = verify_session_token(token)
        if session_payload:
            return str(session_payload.get("sub", "admin"))
        google_info = await verify_google_access_token(token)
        subject = is_valid_google_token_info(google_info)
        if subject:
            return subject

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required for administrative action",
    )
