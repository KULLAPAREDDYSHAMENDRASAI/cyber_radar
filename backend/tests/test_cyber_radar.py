"""Comprehensive unit and integration test suite for Cyber Event Radar backend."""
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.agents.verification_agent import verify_event_record
from backend.app.collectors.base_collector import RawEventCandidate
from backend.app.database import Base, get_db
from backend.app.main import app
from backend.app.models.event import Event
from backend.app.models.location import Location
from backend.app.models.notification import Notification
from backend.app.models.settings import UserSettings
from backend.app.scheduler.jobs import get_scheduler_status, start_scheduler, stop_scheduler
from backend.app.schemas.event import GroqEventAnalysis
from backend.app.services.deduplication import (
    detect_and_record_changes,
    find_duplicate_event,
)
from backend.app.services.email_service import (
    DIGEST_SUBJECT,
    build_digest_sections,
    render_digest_html,
)
from backend.app.services.event_filter import evaluate_event_inclusion
from backend.app.services.event_normalizer import (
    convert_to_timezone,
    format_datetime_in_tz,
    is_future_event,
)
from backend.app.services.geolocation import compute_location_distances, haversine_km
from backend.app.services.groq_service import deterministic_event_analysis
from backend.app.utils.auth import create_session_token
from backend.app.utils.validators import validate_safe_external_url


from sqlalchemy.pool import StaticPool


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSession()
    db.add(
        Location(
            city="Chennai",
            state="Tamil Nadu",
            country="India",
            latitude=13.0827,
            longitude=80.2707,
            search_radius_km=200.0,
            is_enabled=True,
            is_default=True,
        )
    )
    db.add(
        Location(
            city="Bengaluru",
            state="Karnataka",
            country="India",
            latitude=12.9716,
            longitude=77.5946,
            search_radius_km=200.0,
            is_enabled=True,
            is_default=True,
        )
    )
    db.add(
        UserSettings(
            notification_email="student@example.edu",
            notification_frequency="daily",
            notification_time="08:00",
            timezone="Asia/Kolkata",
            online_events_enabled=True,
            email_notifications_enabled=False,
            free_events_only=False,
        )
    )
    db.commit()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def api_client(db_session):
    def _override_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_db
    with patch("backend.app.main.init_db"):
        with TestClient(app) as client:
            yield client
    app.dependency_overrides.clear()


def test_haversine_and_chennai_bengaluru_radius_filtering(db_session):
    locations = db_session.query(Location).all()

    # Vellore (~129 km from Chennai, ~168 km from Bengaluru -> within BOTH 200 km!)
    vellore = compute_location_distances(12.9165, 79.1325, locations)
    assert vellore["distance_from_chennai"] < 200.0
    assert vellore["distance_from_bengaluru"] < 200.0
    assert vellore["near_chennai"] is True
    assert vellore["near_bengaluru"] is True

    # Puducherry (~135 km from Chennai, ~265 km from Bengaluru -> ONLY Chennai!)
    pondicherry = compute_location_distances(11.9416, 79.8083, locations)
    assert pondicherry["near_chennai"] is True
    assert pondicherry["near_bengaluru"] is False

    # Mysuru (~128 km from Bengaluru, ~404 km from Chennai -> ONLY Bengaluru!)
    mysuru = compute_location_distances(12.2958, 76.6394, locations)
    assert mysuru["near_chennai"] is False
    assert mysuru["near_bengaluru"] is True

    # Mumbai (~1030 km from Chennai, ~845 km from Bengaluru -> EXCLUDED!)
    mumbai_ok, reason, _ = evaluate_event_inclusion(
        event_format="Physical",
        online_details="Not specified",
        venue="Mumbai Convention Centre",
        latitude=19.0760,
        longitude=72.8777,
        locations=locations,
        user_settings=db_session.query(UserSettings).first(),
        is_free=True,
    )
    assert mumbai_ok is False
    assert "outside configured search radius" in reason

    # Unverified offline venue coordinates -> EXCLUDED!
    unverified_ok, reason2, _ = evaluate_event_inclusion(
        event_format="Physical",
        online_details="Not specified",
        venue="Unknown Auditorium",
        latitude=None,
        longitude=None,
        locations=locations,
        user_settings=db_session.query(UserSettings).first(),
        is_free=True,
    )
    assert unverified_ok is False
    assert "coordinates could not be verified" in reason2


def test_online_event_filtering(db_session):
    locations = db_session.query(Location).all()
    cfg = db_session.query(UserSettings).first()

    # Online event with verified remote participation details
    ok, _, _ = evaluate_event_inclusion(
        event_format="Online",
        online_details="Remote online CTF via Zoom and CTFtime",
        venue="Online",
        latitude=None,
        longitude=None,
        locations=locations,
        user_settings=cfg,
        is_free=True,
    )
    assert ok is True

    # Online format without explicit participation details -> excluded
    not_ok, _, _ = evaluate_event_inclusion(
        event_format="Online",
        online_details="Not specified",
        venue="Not specified",
        latitude=None,
        longitude=None,
        locations=locations,
        user_settings=cfg,
        is_free=True,
    )
    assert not_ok is False


def test_timezone_and_date_validation():
    utc_dt = datetime(2026, 12, 15, 2, 30, tzinfo=timezone.utc)
    ist_dt = convert_to_timezone(utc_dt, "Asia/Kolkata")
    assert ist_dt.hour == 8
    assert ist_dt.minute == 0
    formatted = format_datetime_in_tz(utc_dt, "Asia/Kolkata")
    assert "IST" in formatted

    past = datetime.now(timezone.utc) - timedelta(days=2)
    future = datetime.now(timezone.utc) + timedelta(days=5)
    assert is_future_event(past) is False
    assert is_future_event(future) is True


def test_url_validation_ssrf_and_xss():
    assert validate_safe_external_url("https://owasp.org/events/")[0] is True
    assert validate_safe_external_url("javascript:alert(1)")[0] is False
    assert validate_safe_external_url("data:text/html,<script>")[0] is False
    assert validate_safe_external_url("http://127.0.0.1:8000/admin")[0] is False
    assert validate_safe_external_url("http://169.254.169.254/latest/meta-data/")[0] is False
    assert validate_safe_external_url("http://10.0.0.5/internal")[0] is False


def test_classification_and_pydantic_validation():
    cand = RawEventCandidate(
        source_event_id="test-1",
        source_name="CTFtime",
        source_url="https://ctftime.org/event/1",
        event_title="Chennai Cyber CTF 2027",
        organizer="Null Chennai",
        description="Hands-on jeopardy Capture The Flag covering web exploitation and cryptography.",
        start_datetime=datetime.now(timezone.utc) + timedelta(days=14),
        event_format="Online",
        online_details="Online via CTFtime",
        official_url="https://ctftime.org/event/1",
        fee="Free",
        is_free=True,
    )
    analysis = deterministic_event_analysis(cand)
    assert isinstance(analysis, GroqEventAnalysis)
    assert analysis.technical_category == "Capture The Flag competitions"
    assert 0 <= analysis.relevance_score <= 100


def test_duplicate_detection_and_change_tracking(db_session):
    future_dt = datetime.now(timezone.utc) + timedelta(days=10)
    ev = Event(
        source_event_id="owasp-101",
        source_name="OWASP",
        event_title="OWASP Chennai AppSec Meetup",
        organizer="OWASP Chennai",
        official_url="https://owasp.org/www-chapter-chennai/",
        canonical_url="https://owasp.org/www-chapter-chennai",
        start_datetime=future_dt,
        venue="IIT Madras Research Park, Chennai",
        event_format="Physical",
        verification_status="Verified",
    )
    db_session.add(ev)
    db_session.commit()

    # Duplicate by URL with tracking query param
    dup1 = find_duplicate_event(
        db_session,
        source_name="Eventbrite",
        source_event_id="eb-99",
        official_url="https://owasp.org/www-chapter-chennai/?utm_source=test",
        event_title="Different Title",
        organizer="Other",
        start_datetime=future_dt,
        venue="Chennai",
    )
    assert dup1 is not None and dup1.id == ev.id

    # Duplicate by fuzzy title + date + organizer
    dup2 = find_duplicate_event(
        db_session,
        source_name="Meetup",
        source_event_id="mu-44",
        official_url="https://www.meetup.com/owasp-chennai/events/123/",
        event_title="OWASP Chennai AppSec Meetup 2026",
        organizer="OWASP Chennai",
        start_datetime=future_dt,
        venue="IIT Madras Research Park, Chennai",
    )
    assert dup2 is not None and dup2.id == ev.id

    # Significant change detection
    changes = detect_and_record_changes(
        db_session,
        ev,
        {"verification_status": "Cancelled", "venue": "Anna University, Chennai"},
    )
    assert len(changes) == 2
    assert any(c.field_changed == "verification_status" and c.is_significant for c in changes)


def test_email_html_generation_and_notification_history(db_session):
    future_dt = datetime.now(timezone.utc) + timedelta(days=3)
    ev = Event(
        source_event_id="ev-1",
        source_name="CTFtime",
        event_title="Global Cyber Defense CTF",
        organizer="CyberSec Org",
        category="Capture The Flag competitions",
        difficulty="Intermediate",
        start_datetime=future_dt,
        registration_deadline=future_dt - timedelta(days=1),
        timezone="UTC",
        event_format="Online",
        venue="Online",
        online_details="Online CTF Platform",
        official_url="https://ctftime.org/",
        registration_url="https://ctftime.org/",
        fee="Free",
        is_free=True,
        relevance_score=90,
        verification_status="Verified",
        near_chennai=False,
        near_bengaluru=False,
        ai_summary="Hands-on global online CTF competition.",
        why_attend="Builds practical exploitation skills.",
    )
    db_session.add(ev)
    db_session.commit()

    cfg = db_session.query(UserSettings).first()
    sections = build_digest_sections(db_session, cfg, include_already_sent=False)
    assert len(sections["online"]) == 1
    assert len(sections["deadlines"]) == 1

    html_body = render_digest_html(sections, tz_name="Asia/Kolkata")
    assert "SECTION A: NEARBY EVENTS" in html_body
    assert "SECTION B: NEARBY EVENTS" in html_body
    assert "SECTION C: GLOBAL ONLINE EVENTS" in html_body
    assert "SECTION D: IMPORTANT REGISTRATION DEADLINES" in html_body
    assert "SECTION E: RECOMMENDED LEARNING RESOURCES" in html_body
    assert "Global Cyber Defense CTF" in html_body
    assert DIGEST_SUBJECT == "[Cyber Event Radar] Your Upcoming Cybersecurity Opportunities"

    # Record sent notification -> unchanged event should not be included again
    db_session.add(
        Notification(
            event_id=ev.id,
            notification_type="daily_digest",
            recipient="student@example.edu",
            subject=DIGEST_SUBJECT,
            notification_status="sent",
        )
    )
    db_session.commit()
    sections_after = build_digest_sections(db_session, cfg, include_already_sent=False)
    assert len(sections_after["online"]) == 0


def test_api_authentication_and_event_crud(api_client):
    # Unauthenticated mutation must be rejected
    unauth = api_client.post(
        "/api/events",
        json={
            "event_title": "Test Event",
            "official_url": "https://owasp.org/events/",
        },
    )
    assert unauth.status_code == 401

    # Claim admin passcode on first run
    claim_resp = api_client.post(
        "/api/auth/claim-admin",
        json={"passcode": "test-passcode-fixture", "email": "student@example.edu"},
    )
    assert claim_resp.status_code == 200
    token = claim_resp.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Authenticated event creation with mocked verification HTTP call
    with patch("backend.app.api.routes.events.verify_event_record", new_callable=AsyncMock) as mock_ver:
        from backend.app.agents.verification_agent import VerificationReport

        mock_ver.return_value = VerificationReport(
            verification_status="Verified",
            registration_status="Registration Open",
            notes="Mocked HTTP 200",
            verified_at=datetime.now(timezone.utc),
        )
        create_resp = api_client.post(
            "/api/events",
            headers=headers,
            json={
                "event_title": "Bengaluru Cloud Security Workshop",
                "organizer": "CloudSec BLR",
                "description": "Hands-on Kubernetes and IAM security workshop in Bengaluru.",
                "category": "Cloud Security",
                "event_type": "Workshops",
                "difficulty": "Intermediate",
                "start_datetime": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
                "timezone": "Asia/Kolkata",
                "event_format": "Physical",
                "venue": "MG Road, Bengaluru",
                "city": "Bengaluru",
                "state": "Karnataka",
                "country": "India",
                "official_url": "https://owasp.org/events/",
                "fee": "Free",
                "is_free": True,
            },
        )
        assert create_resp.status_code == 201
        created = create_resp.json()
        assert created["near_bengaluru"] is True
        assert created["distance_from_bengaluru"] == 0.0
        assert created["verification_status"] == "Verified"

        # Retrieve event
        get_resp = api_client.get(f"/api/events/{created['id']}")
        assert get_resp.status_code == 200
        assert get_resp.json()["event_title"] == "Bengaluru Cloud Security Workshop"


@pytest.mark.asyncio
async def test_scheduler_initialization_and_timezone():
    sched = start_scheduler()
    try:
        status_info = get_scheduler_status()
        assert status_info["running"] is True
        assert "Asia/Kolkata" in status_info["timezone"]
        assert status_info["next_run_time"] is not None
    finally:
        stop_scheduler()


def test_discovery_pipeline_and_search_run_endpoint(api_client):
    from backend.app.collectors.base_collector import CollectorResult
    from backend.app.collectors.community_sources import get_all_collectors

    collectors = get_all_collectors()
    assert len(collectors) == 9

    claim_resp = api_client.post(
        "/api/auth/claim-admin",
        json={"passcode": "test-passcode-fixture", "email": "student@example.edu"},
    )
    token = claim_resp.json()["token"]

    fake_cand = RawEventCandidate(
        source_event_id="ctf-999",
        source_name="CTFtime",
        source_url="https://ctftime.org/event/999",
        event_title="Mocked CTF Pipeline Test",
        organizer="CTF Team",
        description="Online Jeopardy CTF for students.",
        start_datetime=datetime.now(timezone.utc) + timedelta(days=5),
        event_format="Online",
        online_details="Online via CTFtime",
        official_url="https://ctftime.org/event/999",
        fee="Free",
        is_free=True,
    )

    with patch("backend.app.agents.discovery_agent.get_all_collectors") as mock_get_cols, patch(
        "backend.app.agents.discovery_agent.verify_event_record", new_callable=AsyncMock
    ) as mock_ver:
        from backend.app.agents.verification_agent import VerificationReport

        mock_col = AsyncMock()
        mock_col.collect = AsyncMock(
            return_value=CollectorResult(source_name="CTFtime", status="success", events=[fake_cand])
        )
        mock_get_cols.return_value = [mock_col]
        mock_ver.return_value = VerificationReport(
            verification_status="Verified",
            registration_status="Registration Open",
            notes="Mocked HTTP 200",
            verified_at=datetime.now(timezone.utc),
        )

        resp = api_client.post("/api/search/run", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["events_found"] == 1
        assert body["events_added"] == 1


def test_notifications_test_and_digest_with_google_token_and_utf8(api_client, db_session):
    future_dt = datetime.now(timezone.utc) + timedelta(days=4)
    ev = Event(
        source_event_id="utf8-ctf-1",
        source_name="CTFtime",
        event_title="CyberSec Summit — Bengaluru ₹0 Pass",
        organizer="NullSec Café",
        category="Capture The Flag competitions",
        difficulty="Beginner",
        start_datetime=future_dt,
        timezone="Asia/Kolkata",
        event_format="Online",
        venue="Online",
        online_details="Online via Zoom",
        official_url="https://ctftime.org/",
        registration_url="https://ctftime.org/",
        fee="Free",
        is_free=True,
        relevance_score=92,
        verification_status="Verified",
        ai_summary="Hands-on CTF — covering web, pwn & crypto challenges.",
        why_attend="Practical security training.",
    )
    db_session.add(ev)
    db_session.commit()

    # Google OAuth token carrying gmail.send scope (even without email_verified field)
    scope_only_tokeninfo = {
        "scope": "https://www.googleapis.com/auth/gmail.send",
        "expires_in": "3599",
        "sub": "1234567890",
    }

    with patch(
        "backend.app.utils.auth.verify_google_access_token",
        new=AsyncMock(return_value=scope_only_tokeninfo),
    ):
        # Malformed recipient returns 400 cleanly, never 500
        bad_resp = api_client.post(
            "/api/notifications/test",
            headers={
                "Authorization": "Bearer ya29.test-token",
                "X-Gmail-Access-Token": "ya29.test-token",
            },
            json={"recipient_email": "not-an-email", "confirmed_by_user": True},
        )
        assert bad_resp.status_code == 400

        # Mocked Gmail HTTP 200 success for test email & UTF-8 digest email
        with patch("backend.app.services.email_service.httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_resp = AsyncMock()
            mock_resp.status_code = 200
            mock_resp.text = '{"id":"msg_1"}'
            mock_client.post = AsyncMock(return_value=mock_resp)
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client

            test_resp = api_client.post(
                "/api/notifications/test",
                headers={
                    "Authorization": "Bearer ya29.test-token",
                    "X-Gmail-Access-Token": "ya29.test-token",
                },
                json={"recipient_email": "recipient@example.com", "confirmed_by_user": True},
            )
            assert test_resp.status_code == 200
            assert test_resp.json()["status"] == "sent"

            digest_resp = api_client.post(
                "/api/notifications/send-digest",
                headers={
                    "Authorization": "Bearer ya29.test-token",
                    "X-Gmail-Access-Token": "ya29.test-token",
                },
                json={
                    "recipient_email": "recipient@example.com",
                    "confirmed_by_user": True,
                    "preview_only": False,
                },
            )
            assert digest_resp.status_code == 200
            assert digest_resp.json()["status"] == "sent"
            assert digest_resp.json()["events_reported"] == 1


@pytest.mark.asyncio
async def test_groq_model_not_found_fallback_resolution():
    from types import SimpleNamespace
    import httpx
    from groq import NotFoundError
    from backend.app.config import settings
    from backend.app.services import groq_service

    groq_service.reset_groq_model_cache()
    cand = RawEventCandidate(
        source_event_id="groq-fallback-1",
        source_name="CTFtime",
        source_url="https://ctftime.org/event/555",
        event_title="Cloud AppSec CTF 2026",
        organizer="AppSec Guild",
        description="Jeopardy CTF covering cloud IAM and web exploitation.",
        start_datetime=datetime.now(timezone.utc) + timedelta(days=6),
        event_format="Online",
        online_details="Online via CTFtime",
        official_url="https://ctftime.org/event/555",
        fee="Free",
        is_free=True,
    )

    sample_json = """```json
{
  "event_title": "Cloud AppSec CTF 2026",
  "organizer": "AppSec Guild",
  "technical_category": "Capture The Flag competitions",
  "event_type": "CTF competitions",
  "event_description": "Jeopardy CTF covering cloud IAM and web exploitation.",
  "event_date": "2026-12-05T10:00:00Z",
  "end_date": "Not specified",
  "event_timezone": "UTC",
  "event_format": "Online",
  "venue": "Online",
  "online_participation_details": "Online via CTFtime",
  "difficulty_level": "Intermediate",
  "registration_deadline": "Not specified",
  "fee": "Free",
  "certificate_availability": "Not specified",
  "prize_information": "Not specified",
  "networking_opportunities": "Not specified",
  "short_summary": "Online Jeopardy CTF focused on cloud IAM and web exploitation.",
  "detailed_explanation": "Cloud AppSec CTF 2026 tests cloud and web security skills.",
  "why_useful_for_student": "Builds practical CTF and cloud security experience.",
  "required_prerequisites": "Basic web and CLI skills",
  "recommended_preparation_topics": ["Cloud IAM", "Web exploitation"],
  "relevance_score": 90
}
```"""

    req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    resp_404 = httpx.Response(
        404,
        request=req,
        json={"error": {"message": "The model `llama-3.3-70b-versatile` does not exist", "code": "model_not_found"}},
    )
    not_found_exc = NotFoundError("model_not_found", response=resp_404, body=resp_404.json())

    async def fake_create(**kwargs):
        if kwargs["model"] == "llama-3.3-70b-versatile":
            raise not_found_exc
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=sample_json))]
        )

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=fake_create)),
        models=SimpleNamespace(
            list=AsyncMock(
                return_value=SimpleNamespace(
                    data=[
                        SimpleNamespace(id="whisper-large-v3"),
                        SimpleNamespace(id="llama-3.1-8b-instant"),
                    ]
                )
            )
        ),
    )

    with patch.object(settings, "GROQ_API_KEY", "gsk_test_key"), patch.object(
        settings, "GROQ_MODEL", "llama-3.3-70b-versatile"
    ), patch("backend.app.services.groq_service.AsyncGroq", return_value=fake_client):
        analysis, engine = await groq_service.analyze_event_with_groq(cand)
        assert engine == "Groq (llama-3.1-8b-instant)"
        assert analysis.technical_category == "Capture The Flag competitions"
        assert groq_service.get_active_groq_model() == "llama-3.1-8b-instant"

    groq_service.reset_groq_model_cache()


def test_notifications_gmail_errors_return_json_without_gateway_codes(api_client):
    claim_resp = api_client.post(
        "/api/auth/claim-admin",
        json={"passcode": "test-passcode-fixture", "email": "student@example.edu"},
    )
    token = claim_resp.json()["token"]

    with patch(
        "backend.app.api.routes.notifications.send_via_gmail_api",
        new=AsyncMock(return_value=(False, "Gmail OAuth token expired or invalid (Invalid Credentials).")),
    ):
        resp = api_client.post(
            "/api/notifications/test",
            headers={
                "Authorization": f"Bearer {token}",
                "X-Gmail-Access-Token": "ya29.expired",
            },
            json={"recipient_email": "student@example.edu", "confirmed_by_user": True},
        )
        assert resp.status_code == 401
        assert resp.status_code not in (403, 502, 503, 504)
        assert "expired or invalid" in resp.json()["detail"].lower()

    with patch(
        "backend.app.api.routes.notifications.send_via_gmail_api",
        new=AsyncMock(return_value=(False, "Gmail API error (403): Gmail API disabled.")),
    ):
        resp2 = api_client.post(
            "/api/notifications/test",
            headers={
                "Authorization": f"Bearer {token}",
                "X-Gmail-Access-Token": "ya29.blocked",
            },
            json={"recipient_email": "student@example.edu", "confirmed_by_user": True},
        )
        assert resp2.status_code == 400
        assert resp2.status_code not in (403, 502, 503, 504)
        assert "gmail api error" in resp2.json()["detail"].lower()



