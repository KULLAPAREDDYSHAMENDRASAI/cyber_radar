"""Authentication routes for admin session login and first-run admin setup."""
from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.schemas.user import AdminAuthRequest
from backend.app.utils.auth import (
    claim_first_run_passcode,
    create_session_token,
    get_auth_state,
    is_valid_google_token_info,
    verify_admin_passcode,
    verify_google_access_token,
    verify_session_token,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.get("/status")
async def auth_status(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    state = get_auth_state(db)
    authenticated = False
    subject = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
        payload = verify_session_token(token)
        if payload:
            authenticated = True
            subject = payload.get("sub")
        else:
            google_info = await verify_google_access_token(token)
            google_subject = is_valid_google_token_info(google_info)
            if google_subject:
                authenticated = True
                subject = google_subject

    return {
        **state,
        "authenticated": authenticated,
        "subject": subject,
    }


@router.post("/claim-admin")
def claim_admin(body: AdminAuthRequest, db: Session = Depends(get_db)):
    ok = claim_first_run_passcode(body.passcode, body.email, db)
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Admin passcode is already configured or locked by environment variable.",
        )
    token = create_session_token(body.email or "admin")
    return {"authenticated": True, "token": token, "subject": body.email or "admin"}


@router.post("/login")
def login_admin(body: AdminAuthRequest, db: Session = Depends(get_db)):
    if not verify_admin_passcode(body.passcode, db):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin passcode",
        )
    token = create_session_token(body.email or "admin")
    return {"authenticated": True, "token": token, "subject": body.email or "admin"}
