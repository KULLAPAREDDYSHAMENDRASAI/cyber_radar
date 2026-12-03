"""Autonomous discovery pipeline orchestrator."""
import asyncio
from datetime import datetime, timezone
import uuid
from typing import Optional

from sqlalchemy.orm import Session

from backend.app.agents.classification_agent import classify_event_candidate
from backend.app.agents.resource_agent import recommend_resources_for_event
from backend.app.agents.verification_agent import verify_event_record
from backend.app.collectors.base_collector import CollectorResult, RawEventCandidate
from backend.app.collectors.community_sources import get_all_collectors
from backend.app.models.event import Event, Resource
from backend.app.models.location import Location
from backend.app.models.notification import SearchLog
from backend.app.models.settings import UserSettings
from backend.app.services.deduplication import (
    detect_and_record_changes,
    find_duplicate_event,
    record_source_reference,
)
from backend.app.services.event_filter import evaluate_event_inclusion
from backend.app.services.event_normalizer import ensure_utc, normalize_fee
from backend.app.services.geolocation import geocode_query
from backend.app.utils.logger import get_logger
from backend.app.utils.validators import canonicalize_url

logger = get_logger("agents.discovery")

_PIPELINE_LOCK = asyncio.Lock()


async def run_discovery_pipeline(db: Session, check_live_http: bool = True) -> dict:
    """
    Execute full autonomous discovery pipeline:
    1. Load enabled locations & user settings
    2. Run all collectors concurrently with isolation
    3. Geocode physical venues & apply 200 km / online filtering
    4. Classify with Groq AI
    5. Verify official pages & future dates
    6. Deduplicate, store/update DB records, generate learning resources
    7. Persist SearchLog health telemetry per source
    """
    if _PIPELINE_LOCK.locked():
        return {"status": "skipped", "reason": "Discovery pipeline already running"}

    async with _PIPELINE_LOCK:
        run_id = uuid.uuid4().hex[:12]
        started_at = datetime.now(timezone.utc)
        locations = db.query(Location).all()
        user_settings = db.query(UserSettings).first()

        collectors = get_all_collectors()
        results: list[CollectorResult] = await asyncio.gather(
            *(c.collect() for c in collectors),
            return_exceptions=False,
        )

        summary = {
            "run_id": run_id,
            "started_at": started_at.isoformat(),
            "sources_searched": len(results),
            "events_found": 0,
            "events_added": 0,
            "events_updated": 0,
            "events_verified": 0,
            "events_rejected": 0,
            "source_results": [],
        }

        for res in results:
            log_entry = SearchLog(
                run_id=run_id,
                source_name=res.source_name,
                search_started_at=started_at,
                events_found=len(res.events),
                errors=res.error,
                status=res.status,
            )
            db.add(log_entry)
            db.commit()

            added = 0
            updated = 0
            verified = 0
            rejected = 0

            kept_candidates: list[tuple[RawEventCandidate, Optional[float], Optional[float], dict]] = []
            for cand in res.events:
                try:
                    lat: Optional[float] = None
                    lon: Optional[float] = None
                    if cand.event_format in ("Physical", "Hybrid"):
                        geo_query = ", ".join(p for p in [cand.city, cand.state, cand.country] if p) or cand.venue
                        coords = await geocode_query(geo_query, db, allow_remote=True)
                        if coords:
                            lat, lon, _ = coords

                    included, _reason, dist_info = evaluate_event_inclusion(
                        event_format=cand.event_format,
                        online_details=cand.online_details,
                        venue=cand.venue,
                        latitude=lat,
                        longitude=lon,
                        locations=locations,
                        user_settings=user_settings,
                        is_free=cand.is_free,
                    )
                    if not included:
                        rejected += 1
                    else:
                        kept_candidates.append((cand, lat, lon, dist_info))
                except Exception as exc:
                    rejected += 1
                    logger.warning(f"Error filtering candidate '{cand.event_title}': {exc}")

            sem = asyncio.Semaphore(6)

            async def _enrich_one(
                item: tuple[RawEventCandidate, Optional[float], Optional[float], dict]
            ):
                cand, lat, lon, dist_info = item
                async with sem:
                    analysis, ai_engine = await classify_event_candidate(cand)
                    start_utc = ensure_utc(cand.start_datetime)
                    end_utc = ensure_utc(cand.end_datetime)
                    verification = await verify_event_record(
                        official_url=cand.official_url,
                        registration_url=cand.registration_url,
                        start_datetime=start_utc,
                        end_datetime=end_utc,
                        event_format=cand.event_format,
                        latitude=lat,
                        longitude=lon,
                        online_details=cand.online_details,
                        check_live_http=check_live_http,
                    )
                    return (cand, lat, lon, dist_info, analysis, ai_engine, verification)

            enriched_results = await asyncio.gather(
                *(_enrich_one(item) for item in kept_candidates),
                return_exceptions=True,
            )

            for item_res in enriched_results:
                if isinstance(item_res, Exception):
                    rejected += 1
                    logger.warning(f"Error enriching candidate: {item_res}")
                    continue
                cand, lat, lon, dist_info, analysis, ai_engine, verification = item_res
                try:
                    outcome = _persist_candidate(
                        db=db,
                        cand=cand,
                        lat=lat,
                        lon=lon,
                        dist_info=dist_info,
                        analysis=analysis,
                        ai_engine=ai_engine,
                        verification=verification,
                    )
                    db.commit()
                    if outcome == "added":
                        added += 1
                    elif outcome == "updated":
                        updated += 1
                    elif outcome == "rejected":
                        rejected += 1
                    if outcome in ("added", "updated"):
                        verified += 1
                except Exception as exc:
                    db.rollback()
                    rejected += 1
                    logger.warning(f"Error persisting candidate '{cand.event_title}': {exc}")

            log_entry.events_added = added
            log_entry.events_updated = updated
            log_entry.events_verified = verified
            log_entry.events_rejected = rejected
            log_entry.search_completed_at = datetime.now(timezone.utc)
            db.commit()

            summary["events_found"] += len(res.events)
            summary["events_added"] += added
            summary["events_updated"] += updated
            summary["events_verified"] += verified
            summary["events_rejected"] += rejected
            summary["source_results"].append(
                {
                    "source_name": res.source_name,
                    "status": res.status,
                    "events_found": len(res.events),
                    "events_added": added,
                    "events_updated": updated,
                    "events_rejected": rejected,
                    "error": res.error,
                    "duration_ms": res.duration_ms,
                }
            )

        summary["completed_at"] = datetime.now(timezone.utc).isoformat()
        return summary


def _persist_candidate(
    *,
    db: Session,
    cand: RawEventCandidate,
    lat: Optional[float],
    lon: Optional[float],
    dist_info: dict,
    analysis,
    ai_engine: str,
    verification,
) -> str:
    fee_str, is_free = normalize_fee(
        analysis.fee if analysis.fee != "Not specified" else cand.fee,
        cand.is_free,
    )
    start_utc = ensure_utc(cand.start_datetime)
    end_utc = ensure_utc(cand.end_datetime)
    deadline_utc = ensure_utc(cand.registration_deadline)

    if verification.verification_status == "Completed":
        return "rejected"

    existing = find_duplicate_event(
        db,
        source_name=cand.source_name,
        source_event_id=cand.source_event_id,
        official_url=cand.official_url,
        event_title=cand.event_title,
        organizer=cand.organizer,
        start_datetime=start_utc,
        venue=cand.venue,
    )

    if existing:
        updates = {
            "description": cand.description or existing.description,
            "ai_summary": analysis.short_summary,
            "ai_explanation": analysis.detailed_explanation,
            "why_attend": analysis.why_useful_for_student,
            "prerequisites": analysis.required_prerequisites,
            "preparation_topics": analysis.recommended_preparation_topics,
            "ai_engine": ai_engine,
            "category": analysis.technical_category,
            "event_type": analysis.event_type,
            "difficulty": analysis.difficulty_level,
            "start_datetime": start_utc or existing.start_datetime,
            "end_datetime": end_utc or existing.end_datetime,
            "registration_deadline": deadline_utc or existing.registration_deadline,
            "venue": cand.venue if cand.venue != "Not specified" else existing.venue,
            "event_format": cand.event_format,
            "online_details": cand.online_details,
            "latitude": lat if lat is not None else existing.latitude,
            "longitude": lon if lon is not None else existing.longitude,
            "distance_from_chennai": dist_info["distance_from_chennai"],
            "distance_from_bengaluru": dist_info["distance_from_bengaluru"],
            "near_chennai": dist_info["near_chennai"],
            "near_bengaluru": dist_info["near_bengaluru"],
            "matched_locations": dist_info["matched_locations"],
            "fee": fee_str,
            "is_free": is_free,
            "registration_status": verification.registration_status,
            "verification_status": verification.verification_status,
            "verification_notes": verification.notes,
            "relevance_score": analysis.relevance_score,
            "last_verified_at": verification.verified_at,
        }
        detect_and_record_changes(db, existing, updates)
        record_source_reference(db, existing, cand.source_name, cand.source_url)
        db.flush()
        return "updated"

    new_event = Event(
        source_event_id=cand.source_event_id,
        source_name=cand.source_name,
        event_title=cand.event_title,
        organizer=cand.organizer or analysis.organizer,
        description=cand.description or analysis.event_description,
        ai_summary=analysis.short_summary,
        ai_explanation=analysis.detailed_explanation,
        why_attend=analysis.why_useful_for_student,
        prerequisites=analysis.required_prerequisites,
        preparation_topics=analysis.recommended_preparation_topics,
        ai_engine=ai_engine,
        category=analysis.technical_category,
        event_type=analysis.event_type,
        difficulty=analysis.difficulty_level,
        start_datetime=start_utc,
        end_datetime=end_utc,
        timezone=cand.timezone or "UTC",
        event_format=cand.event_format,
        venue=cand.venue,
        online_details=cand.online_details,
        city=cand.city,
        state=cand.state,
        country=cand.country,
        latitude=lat,
        longitude=lon,
        distance_from_chennai=dist_info["distance_from_chennai"],
        distance_from_bengaluru=dist_info["distance_from_bengaluru"],
        near_chennai=dist_info["near_chennai"],
        near_bengaluru=dist_info["near_bengaluru"],
        matched_locations=dist_info["matched_locations"],
        official_url=cand.official_url,
        registration_url=cand.registration_url or cand.official_url,
        canonical_url=canonicalize_url(cand.official_url),
        registration_deadline=deadline_utc,
        fee=fee_str,
        is_free=is_free,
        certificate_available=analysis.certificate_availability,
        prize_info=analysis.prize_information,
        networking_opportunities=analysis.networking_opportunities,
        registration_status=verification.registration_status,
        relevance_score=analysis.relevance_score,
        verification_status=verification.verification_status,
        verification_notes=verification.notes,
        is_active=True,
        last_verified_at=verification.verified_at,
    )
    db.add(new_event)
    db.flush()

    record_source_reference(db, new_event, cand.source_name, cand.source_url)
    for res_item in recommend_resources_for_event(
        new_event.category,
        new_event.event_title,
        new_event.preparation_topics or [],
    ):
        db.add(Resource(event_id=new_event.id, **res_item))
    db.flush()
    return "added"
