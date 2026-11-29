"""User settings REST endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models.settings import UserSettings
from backend.app.scheduler.jobs import reschedule_daily_job
from backend.app.schemas.user import UserSettingsOut, UserSettingsUpdate
from backend.app.utils.auth import require_authenticated_admin

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("", response_model=UserSettingsOut)
def get_user_settings(db: Session = Depends(get_db)):
    cfg = db.query(UserSettings).first()
    if not cfg:
        raise HTTPException(status_code=404, detail="Settings not found")
    return cfg


@router.patch("", response_model=UserSettingsOut)
def update_user_settings(
    payload: UserSettingsUpdate,
    _admin: str = Depends(require_authenticated_admin),
    db: Session = Depends(get_db),
):
    cfg = db.query(UserSettings).first()
    if not cfg:
        raise HTTPException(status_code=404, detail="Settings not found")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(cfg, k, v)
    db.commit()
    db.refresh(cfg)
    if "notification_time" in data or "timezone" in data:
        reschedule_daily_job(cfg.notification_time, cfg.timezone)
    return cfg
