"""Search trigger and connector health history routes."""
from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.agents.discovery_agent import run_discovery_pipeline
from backend.app.database import get_db
from backend.app.models.notification import SearchLog
from backend.app.scheduler.jobs import get_scheduler_status
from backend.app.schemas.user import SearchLogOut
from backend.app.utils.auth import require_authenticated_admin

router = APIRouter(prefix="/api/search", tags=["search"])


@router.post("/run")
async def trigger_search(
    _admin: str = Depends(require_authenticated_admin),
    db: Session = Depends(get_db),
):
    summary = await run_discovery_pipeline(db, check_live_http=True)
    return summary


@router.get("/history")
def get_search_history(limit: int = 50, db: Session = Depends(get_db)):
    logs: List[SearchLog] = (
        db.query(SearchLog)
        .order_by(SearchLog.search_started_at.desc(), SearchLog.id.desc())
        .limit(min(limit, 200))
        .all()
    )
    return {
        "scheduler": get_scheduler_status(),
        "logs": [SearchLogOut.model_validate(item) for item in logs],
    }
