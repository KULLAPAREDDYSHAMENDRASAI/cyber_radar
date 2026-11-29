"""HTML email digest generator and Gmail API delivery service."""
import base64
from datetime import datetime, timedelta, timezone
from email.header import Header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import html
import re
from typing import Optional

import httpx
from sqlalchemy.orm import Session

from backend.app.models.event import Event
from backend.app.models.notification import Notification
from backend.app.models.settings import UserSettings
from backend.app.services.event_normalizer import format_datetime_in_tz
from backend.app.utils.logger import get_logger

logger = get_logger("services.email")

DIGEST_SUBJECT = "[Cyber Event Radar] Your Upcoming Cybersecurity Opportunities"
GMAIL_SEND_ENDPOINT = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"


def _esc(val: Optional[str]) -> str:
    return html.escape(str(val or "Not specified"), quote=True)


def _render_event_card(ev: Event, tz_name: str, ref_distance_label: str) -> str:
    start_str = format_datetime_in_tz(ev.start_datetime, tz_name)
    deadline_str = format_datetime_in_tz(ev.registration_deadline, tz_name) if ev.registration_deadline else "Not specified"
    res_links = "".join(
        f'<li style="margin:4px 0;"><a href="{_esc(r.resource_url)}" style="color:#00BFFF;text-decoration:none;">{_esc(r.resource_name)}</a> — <span style="color:#9CA3AF;">{_esc(r.preparation_topic)}</span></li>'
        for r in (ev.resources or [])[:3]
    )
    reg_url = ev.registration_url or ev.official_url
    return f"""
    <div style="background:#111318;border:1px solid #222631;border-radius:8px;padding:18px;margin-bottom:14px;">
      <div style="font-size:12px;color:#00BFFF;font-weight:600;margin-bottom:4px;">
        {_esc(ev.category)} &middot; {_esc(ev.difficulty)} &middot; Score {ev.relevance_score}/100 &middot; {_esc(ev.verification_status)}
      </div>
      <h3 style="margin:0 0 6px 0;font-size:17px;color:#F5F5F5;">{_esc(ev.event_title)}</h3>
      <div style="font-size:13px;color:#9CA3AF;margin-bottom:10px;">
        Organizer: <strong style="color:#E5E7EB;">{_esc(ev.organizer)}</strong>
      </div>
      <table style="width:100%;border-collapse:collapse;font-size:13px;color:#D1D5DB;margin-bottom:10px;">
        <tr><td style="padding:3px 0;color:#888888;width:155px;">Date &amp; Time:</td><td>{_esc(start_str)} (Event TZ: {_esc(ev.timezone)})</td></tr>
        <tr><td style="padding:3px 0;color:#888888;">Venue / Mode:</td><td>{_esc(ev.venue)} ({_esc(ev.event_format)})</td></tr>
        <tr><td style="padding:3px 0;color:#888888;">Distance:</td><td>{_esc(ref_distance_label)}</td></tr>
        <tr><td style="padding:3px 0;color:#888888;">Fee &amp; Deadline:</td><td>{_esc(ev.fee)} &middot; Deadline: {_esc(deadline_str)} &middot; {_esc(ev.registration_status)}</td></tr>
      </table>
      <p style="margin:8px 0;font-size:13px;line-height:1.5;color:#E5E7EB;"><strong>Summary:</strong> {_esc(ev.ai_summary or (ev.description or '')[:240])}</p>
      <p style="margin:6px 0 10px 0;font-size:13px;line-height:1.5;color:#CBD5E1;"><strong>Why attend:</strong> {_esc(ev.why_attend or 'Hands-on technical skill building and networking.')}</p>
      {f'<div style="margin:8px 0;"><div style="font-size:12px;color:#888888;margin-bottom:4px;">Preparation Resources:</div><ul style="margin:0;padding-left:18px;font-size:12px;">{res_links}</ul></div>' if res_links else ''}
      <div style="margin-top:12px;">
        <a href="{_esc(reg_url)}" style="display:inline-block;background:#007BA7;color:#FFFFFF;text-decoration:none;padding:8px 14px;border-radius:6px;font-size:13px;font-weight:600;margin-right:8px;">Official Registration</a>
        <a href="{_esc(ev.official_url)}" style="display:inline-block;border:1px solid #334155;color:#F5F5F5;text-decoration:none;padding:8px 14px;border-radius:6px;font-size:13px;">Event Page</a>
      </div>
    </div>
    """


def build_digest_sections(db: Session, user_settings: UserSettings, include_already_sent: bool = False) -> dict:
    """Partition active future verified/partially-verified events into email sections A–E."""
    now = datetime.now(timezone.utc)
    already_sent_ids = set()
    if not include_already_sent:
        sent_rows = (
            db.query(Notification.event_id)
            .filter(
                Notification.event_id.isnot(None),
                Notification.notification_type == "daily_digest",
                Notification.notification_status == "sent",
            )
            .all()
        )
        already_sent_ids = {r[0] for r in sent_rows}

    events = (
        db.query(Event)
        .filter(
            Event.is_active.is_(True),
            Event.verification_status.in_(["Verified", "Partially Verified"]),
        )
        .order_by(Event.relevance_score.desc(), Event.start_datetime.asc())
        .all()
    )

    chennai_events: list[Event] = []
    bengaluru_events: list[Event] = []
    online_events: list[Event] = []
    deadline_events: list[Event] = []
    resources_map: dict[str, dict] = {}

    for ev in events:
        if ev.id in already_sent_ids:
            continue
        if user_settings.free_events_only and ev.is_free is False:
            continue

        if ev.near_chennai:
            chennai_events.append(ev)
        if ev.near_bengaluru:
            bengaluru_events.append(ev)
        if ev.event_format in ("Online", "Hybrid") and not ev.near_chennai and not ev.near_bengaluru:
            if user_settings.online_events_enabled:
                online_events.append(ev)
        elif ev.event_format == "Hybrid" and (ev.near_chennai or ev.near_bengaluru) and user_settings.online_events_enabled:
            online_events.append(ev)

        if ev.registration_deadline:
            dl = ev.registration_deadline
            if dl.tzinfo is None:
                dl = dl.replace(tzinfo=timezone.utc)
            if now <= dl <= now + timedelta(days=10):
                deadline_events.append(ev)

        for res in ev.resources or []:
            resources_map[res.resource_url] = {
                "name": res.resource_name,
                "url": res.resource_url,
                "description": res.resource_description,
                "topic": res.preparation_topic,
            }

    return {
        "chennai": chennai_events[:8],
        "bengaluru": bengaluru_events[:8],
        "online": online_events[:10],
        "deadlines": deadline_events[:8],
        "resources": list(resources_map.values())[:10],
    }


def render_digest_html(sections: dict, tz_name: str = "Asia/Kolkata") -> str:
    """Render responsive HTML digest matching Sections A through E."""
    sec_a = "".join(
        _render_event_card(
            ev,
            tz_name,
            f"{ev.distance_from_chennai} km from Chennai" if ev.distance_from_chennai is not None else "Chennai Region",
        )
        for ev in sections["chennai"]
    ) or '<p style="color:#888888;font-size:13px;">No new events near Chennai in this cycle.</p>'

    sec_b = "".join(
        _render_event_card(
            ev,
            tz_name,
            f"{ev.distance_from_bengaluru} km from Bengaluru" if ev.distance_from_bengaluru is not None else "Bengaluru Region",
        )
        for ev in sections["bengaluru"]
    ) or '<p style="color:#888888;font-size:13px;">No new events near Bengaluru in this cycle.</p>'

    sec_c = "".join(
        _render_event_card(ev, tz_name, "Global Online Participation")
        for ev in sections["online"]
    ) or '<p style="color:#888888;font-size:13px;">No new global online events in this cycle.</p>'

    sec_d = "".join(
        f'<li style="margin:6px 0;color:#E5E7EB;font-size:13px;"><strong>{_esc(ev.event_title)}</strong> — Deadline: <span style="color:#FF1744;font-weight:600;">{_esc(format_datetime_in_tz(ev.registration_deadline, tz_name))}</span> (<a href="{_esc(ev.registration_url or ev.official_url)}" style="color:#00BFFF;">Register</a>)</li>'
        for ev in sections["deadlines"]
    ) or '<li style="color:#888888;font-size:13px;">No urgent deadlines within the next 10 days.</li>'

    sec_e = "".join(
        f'<li style="margin:6px 0;color:#E5E7EB;font-size:13px;"><a href="{_esc(r["url"])}" style="color:#00BFFF;font-weight:600;text-decoration:none;">{_esc(r["name"])}</a> — {_esc(r["description"])}</li>'
        for r in sections["resources"]
    ) or '<li style="color:#888888;font-size:13px;">No additional learning resources for this cycle.</li>'

    return f"""<!doctype html>
<html>
<body style="margin:0;padding:0;background:#050505;color:#F5F5F5;font-family:Arial,Helvetica,sans-serif;">
  <div style="max-width:680px;margin:0 auto;padding:24px 16px;">
    <div style="background:#111318;border:1px solid #1E293B;border-radius:10px;padding:24px;margin-bottom:20px;">
      <div style="font-size:12px;color:#00BFFF;letter-spacing:0.06em;font-weight:700;">CYBER EVENT RADAR</div>
      <h1 style="margin:6px 0 6px 0;font-size:22px;color:#F5F5F5;">Your Upcoming Cybersecurity Opportunities</h1>
      <p style="margin:0;font-size:13px;color:#888888;">Discover. Verify. Participate. &middot; Timezone: {_esc(tz_name)}</p>
    </div>

    <h2 style="font-size:15px;color:#00BFFF;border-bottom:1px solid #1F2937;padding-bottom:6px;">SECTION A: NEARBY EVENTS &ndash; CHENNAI</h2>
    {sec_a}

    <h2 style="font-size:15px;color:#00BFFF;border-bottom:1px solid #1F2937;padding-bottom:6px;margin-top:24px;">SECTION B: NEARBY EVENTS &ndash; BENGALURU</h2>
    {sec_b}

    <h2 style="font-size:15px;color:#00BFFF;border-bottom:1px solid #1F2937;padding-bottom:6px;margin-top:24px;">SECTION C: GLOBAL ONLINE EVENTS</h2>
    {sec_c}

    <h2 style="font-size:15px;color:#FF1744;border-bottom:1px solid #1F2937;padding-bottom:6px;margin-top:24px;">SECTION D: IMPORTANT REGISTRATION DEADLINES</h2>
    <ul style="padding-left:18px;">{sec_d}</ul>

    <h2 style="font-size:15px;color:#00BFFF;border-bottom:1px solid #1F2937;padding-bottom:6px;margin-top:24px;">SECTION E: RECOMMENDED LEARNING RESOURCES</h2>
    <ul style="padding-left:18px;">{sec_e}</ul>

    <div style="margin-top:28px;padding-top:16px;border-top:1px solid #1F2937;font-size:11px;color:#6B7280;">
      Sent by Cyber Event Radar with your authorized Gmail connection. Unchanged events are omitted automatically.
    </div>
  </div>
</body>
</html>"""


def render_test_email_html(recipient_email: str, tz_name: str = "Asia/Kolkata") -> str:
    now_str = format_datetime_in_tz(datetime.now(timezone.utc), tz_name)
    return f"""<!doctype html>
<html>
<body style="margin:0;padding:24px;background:#050505;color:#F5F5F5;font-family:Arial,Helvetica,sans-serif;">
  <div style="max-width:560px;margin:0 auto;background:#111318;border:1px solid #1E293B;border-radius:10px;padding:24px;">
    <div style="font-size:12px;color:#00BFFF;font-weight:700;">CYBER EVENT RADAR</div>
    <h1 style="margin:8px 0;font-size:20px;color:#F5F5F5;">Gmail Delivery Verification</h1>
    <p style="font-size:14px;line-height:1.5;color:#D1D5DB;">
      This is a test notification confirming that Cyber Event Radar is authorized to send cybersecurity event digests to
      <strong>{_esc(recipient_email)}</strong>.
    </p>
    <p style="font-size:12px;color:#888888;">Timestamp: {_esc(now_str)}</p>
  </div>
</body>
</html>"""


_SIMPLE_EMAIL_RE = re.compile(r"^[^\s@<>\"']+@[^\s@<>\"']+\.[^\s@<>\"']+$")


def normalize_recipient_email(recipient_email: str) -> str:
    cleaned = (recipient_email or "").replace("\r", "").replace("\n", "").strip()
    if not cleaned or not _SIMPLE_EMAIL_RE.match(cleaned):
        raise ValueError("Invalid recipient email address.")
    return cleaned


async def send_via_gmail_api(
    *,
    gmail_access_token: str,
    recipient_email: str,
    subject: str,
    html_body: str,
) -> tuple[bool, Optional[str]]:
    """Send an HTML email via the Gmail API using the user's OAuth 2.0 Bearer access token."""
    if not gmail_access_token:
        return False, "Gmail OAuth access token is required. Sign in with Google to authorize sending."

    try:
        clean_recipient = normalize_recipient_email(recipient_email)
        clean_subject = (subject or "").replace("\r", " ").replace("\n", " ").strip()

        msg = MIMEMultipart("alternative")
        msg["To"] = clean_recipient
        msg["Subject"] = str(Header(clean_subject, "utf-8"))
        msg.attach(
            MIMEText(
                "Please view this cybersecurity event digest in an HTML-capable email client.",
                "plain",
                "utf-8",
            )
        )
        msg.attach(MIMEText(html_body or "", "html", "utf-8"))

        raw_b64 = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                GMAIL_SEND_ENDPOINT,
                headers={
                    "Authorization": f"Bearer {gmail_access_token}",
                    "Content-Type": "application/json",
                },
                json={"raw": raw_b64},
            )
            if resp.status_code in (200, 201):
                return True, None
            err_detail = resp.text[:300]
            try:
                err_json = resp.json()
                g_msg = err_json.get("error", {}).get("message")
                if g_msg:
                    err_detail = str(g_msg)[:300]
            except Exception:
                pass
            logger.warning(f"Gmail API returned {resp.status_code}: {err_detail}")
            if resp.status_code == 401:
                return (
                    False,
                    f"Gmail OAuth token expired or invalid ({err_detail}). Disconnect and sign in with Google again.",
                )
            return False, f"Gmail API error ({resp.status_code}): {err_detail}"
    except Exception as exc:
        logger.warning(f"Gmail API send exception: {exc}")
        return False, f"Gmail API request failed: {str(exc)[:200]}"
