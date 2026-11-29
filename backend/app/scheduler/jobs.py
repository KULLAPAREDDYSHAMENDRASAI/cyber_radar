"""APScheduler automation engine executing daily at 8:00 AM IST (Asia/Kolkata)."""
from datetime import datetime, timezone
from typing import Optional
from zoneinfo import ZoneInfo

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from backend.app.agents.discovery_agent import run_discovery_pipeline
from backend.app.config import settings
from backend.app.database import SessionLocal
from backend.app.models.settings import UserSettings
from backend.app.utils.logger import get_logger

logger = get_logger("scheduler.jobs")

_scheduler: Optional[AsyncIOScheduler] = None
_JOB_ID = "daily_cyber_radar_discovery"


async def scheduled_daily_job() -> None:
    """Autonomous daily discovery job at configured IST schedule."""
    logger.info("Starting scheduled Cyber Event Radar discovery job")
    db = SessionLocal()
    try:
        summary = await run_discovery_pipeline(db, check_live_http=True)
        logger.info(
            f"Scheduled run {summary.get('run_id')} finished: "
            f"found={summary.get('events_found', 0)}, added={summary.get('events_added', 0)}"
        )
    except Exception as exc:
        logger.error(f"Scheduled daily discovery job failed: {exc}")
    finally:
        db.close()


def start_scheduler() -> AsyncIOScheduler:
    """Initialize and start APScheduler with explicit Asia/Kolkata timezone."""
    global _scheduler
    if _scheduler and _scheduler.running:
        return _scheduler

    tz_name = settings.APP_TIMEZONE
    hour, minute = 8, 0
    db = SessionLocal()
    try:
        user_cfg = db.query(UserSettings).first()
        if user_cfg:
            tz_name = user_cfg.timezone or settings.APP_TIMEZONE
            parts = (user_cfg.notification_time or "08:00").split(":")
            if len(parts) == 2:
                hour, minute = int(parts[0]), int(parts[1])
    except Exception:
        pass
    finally:
        db.close()

    tz = ZoneInfo(tz_name)
    _scheduler = AsyncIOScheduler(timezone=tz)
    _scheduler.add_job(
        scheduled_daily_job,
        trigger=CronTrigger(hour=hour, minute=minute, timezone=tz),
        id=_JOB_ID,
        max_instances=1,
        coalesce=True,
        replace_existing=True,
    )
    _scheduler.start()
    logger.info(f"APScheduler started: daily job at {hour:02d}:{minute:02d} ({tz_name})")
    return _scheduler


def reschedule_daily_job(notification_time: str, tz_name: str) -> None:
    """Reschedule daily discovery job when user updates time or timezone."""
    if not _scheduler or not _scheduler.running:
        return
    try:
        hour_str, min_str = notification_time.split(":")
        hour, minute = int(hour_str), int(min_str)
        tz = ZoneInfo(tz_name)
        _scheduler.reschedule_job(
            _JOB_ID,
            trigger=CronTrigger(hour=hour, minute=minute, timezone=tz),
        )
        logger.info(f"Rescheduled daily job to {hour:02d}:{minute:02d} ({tz_name})")
    except Exception as exc:
        logger.warning(f"Could not reschedule job: {exc}")


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        _scheduler = None


def get_scheduler_status() -> dict:
    if not _scheduler or not _scheduler.running:
        return {"running": False, "next_run_time": None, "timezone": settings.APP_TIMEZONE}
    job = _scheduler.get_job(_JOB_ID)
    next_run = job.next_run_time.isoformat() if job and job.next_run_time else None
    return {
        "running": True,
        "next_run_time": next_run,
        "timezone": str(_scheduler.timezone),
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }
