"""Pydantic schemas for locations."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class LocationCreate(BaseModel):
    city: str = Field(..., min_length=2, max_length=150)
    state: Optional[str] = Field(default=None, max_length=150)
    country: str = Field(default="India", max_length=150)
    search_radius_km: float = Field(default=200.0, ge=5.0, le=2000.0)
    is_enabled: bool = True
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)


class LocationUpdate(BaseModel):
    search_radius_km: Optional[float] = Field(default=None, ge=5.0, le=2000.0)
    is_enabled: Optional[bool] = None
    state: Optional[str] = Field(default=None, max_length=150)


class LocationOut(BaseModel):
    id: int
    city: str
    state: Optional[str]
    country: str
    latitude: float
    longitude: float
    search_radius_km: float
    is_enabled: bool
    is_default: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
