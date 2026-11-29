"""Classification agent delegating structured extraction to Groq service."""
from typing import Tuple

from backend.app.collectors.base_collector import RawEventCandidate
from backend.app.schemas.event import GroqEventAnalysis
from backend.app.services.groq_service import analyze_event_with_groq


async def classify_event_candidate(candidate: RawEventCandidate) -> Tuple[GroqEventAnalysis, str]:
    """Classify and enrich a normalized event candidate via Groq (or deterministic fallback)."""
    return await analyze_event_with_groq(candidate)
