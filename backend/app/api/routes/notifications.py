"""Notification history, HTML digest preview, test email, and Gmail API send routes."""
from typing import List, Optional
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models.notification import Notification
from backend.app.models.settings import UserSettings
from backend.app.schemas.user import NotificationOut, SendDigestRequest, TestEmailRequest
from backend.app.services.email_service import (
    DIGEST_SUBJECT,
    build_digest_sections,
    normalize_recipient_email,
    render_digest_html,
    render_test_email_html,
    send_via_gmail_api,
)
from backend.app.utils.auth import require_authenticated_admin

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("", response_model=List[NotificationOut])
def list_notifications(limit: int = 100, db: Session = Depends(get_db)):
    return (
        db.query(Notification)
        .order_by(Notification.email_sent_at.desc(), Notification.id.desc())
        .limit(min(limit, 250))
        .all()
    )


@router.get("/preview")
def preview_digest(include_already_sent: bool = True, db: Session = Depends(get_db)):
    user_settings = db.query(UserSettings).first()
    if not user_settings:
        raise HTTPException(status_code=404, detail="Settings not initialized")
    sections = build_digest_sections(db, user_settings, include_already_sent=include_already_sent)
    html_body = render_digest_html(sections, tz_name=user_settings.timezone)
    return {
        "subject": DIGEST_SUBJECT,
        "counts": {
            "chennai": len(sections["chennai"]),
            "bengaluru": len(sections["bengaluru"]),
            "online": len(sections["online"]),
            "deadlines": len(sections["deadlines"]),
            "resources": len(sections["resources"]),
        },
        "html": html_body,
    }


@router.post("/test")
async def send_test_email(
    payload: TestEmailRequest,
    x_gmail_access_token: Optional[str] = Header(default=None),
    _admin: str = Depends(require_authenticated_admin),
    db: Session = Depends(get_db),
):
    if not payload.confirmed_by_user:
        raise HTTPException(
            status_code=400,
            detail="Explicit user confirmation is required before sending an email.",
        )
    if not x_gmail_access_token:
        raise HTTPException(
            status_code=401,
            detail="Missing Gmail OAuth access token. Sign in with Google first.",
        )
    try:
        recipient = normalize_recipient_email(payload.recipient_email)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    user_settings = db.query(UserSettings).first()
    tz_name = user_settings.timezone if user_settings else "Asia/Kolkata"
    subject = "[Cyber Event Radar] Test Email Verification"
    html_body = render_test_email_html(recipient, tz_name=tz_name)
    ok, err = await send_via_gmail_api(
        gmail_access_token=x_gmail_access_token,
        recipient_email=recipient,
        subject=subject,
        html_body=html_body,
    )
    record = Notification(
        event_id=None,
        notification_type="test_email",
        recipient=recipient,
        subject=subject,
        notification_status="sent" if ok else "failed",
        error_message=err,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    if not ok:
        err_msg = err or "Gmail send failed"
        err_status = 401 if "expired or invalid" in err_msg.lower() else 400
        raise HTTPException(status_code=err_status, detail=err_msg)
    return {"status": "sent", "notification": NotificationOut.model_validate(record)}


@router.post("/send-digest")
async def send_digest_email(
    payload: SendDigestRequest,
    x_gmail_access_token: Optional[str] = Header(default=None),
    _admin: str = Depends(require_authenticated_admin),
    db: Session = Depends(get_db),
):
    user_settings = db.query(UserSettings).first()
    if not user_settings:
        raise HTTPException(status_code=404, detail="Settings not initialized")

    raw_recipient = (payload.recipient_email or user_settings.notification_email or "").strip()
    sections = build_digest_sections(db, user_settings, include_already_sent=False)
    total_events = len(sections["chennai"]) + len(sections["bengaluru"]) + len(sections["online"])
    html_body = render_digest_html(sections, tz_name=user_settings.timezone)

    if payload.preview_only:
        return {"status": "preview", "total_events": total_events, "html": html_body}

    if not payload.confirmed_by_user:
        raise HTTPException(
            status_code=400,
            detail="Explicit user confirmation is required before sending email digest.",
        )
    if not raw_recipient:
        raise HTTPException(status_code=400, detail="Recipient email address is not configured.")
    try:
        recipient = normalize_recipient_email(raw_recipient)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if total_events == 0 and not user_settings.empty_digest_enabled:
        return {"status": "skipped", "reason": "No new events to report and empty digest disabled."}
    if not x_gmail_access_token:
        raise HTTPException(
            status_code=401,
            detail="Missing Gmail OAuth access token. Sign in with Google first.",
        )

    ok, err = await send_via_gmail_api(
        gmail_access_token=x_gmail_access_token,
        recipient_email=recipient,
        subject=DIGEST_SUBJECT,
        html_body=html_body,
    )

    seen_ids = set()
    for ev in sections["chennai"] + sections["bengaluru"] + sections["online"]:
        if ev.id in seen_ids:
            continue
        seen_ids.add(ev.id)
        db.add(
            Notification(
                event_id=ev.id,
                notification_type="daily_digest",
                recipient=recipient,
                subject=DIGEST_SUBJECT,
                notification_status="sent" if ok else "failed",
                error_message=err,
            )
        )
    if not seen_ids:
        db.add(
            Notification(
                event_id=None,
                notification_type="daily_digest",
                recipient=recipient,
                subject=DIGEST_SUBJECT,
                notification_status="sent" if ok else "failed",
                error_message=err,
            )
        )
    db.commit()
    if not ok:
        err_msg = err or "Gmail digest send failed"
        err_status = 401 if "expired or invalid" in err_msg.lower() else 400
        raise HTTPException(status_code=err_status, detail=err_msg)
    return {"status": "sent", "events_reported": len(seen_ids), "recipient": recipient}
