"""Configuration management for Cyber Event Radar backend."""
from functools import lru_cache
import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")


class Settings:
    """Application settings loaded from environment variables."""

    APP_NAME: str = "Cyber Event Radar"
    APP_TAGLINE: str = "Discover. Verify. Participate."
    APP_VERSION: str = "1.0.0"

    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "").strip()
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip() or "llama-3.3-70b-versatile"

    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{ROOT_DIR / 'data' / 'cyber_radar.db'}").strip()
    APP_TIMEZONE: str = os.getenv("APP_TIMEZONE", "Asia/Kolkata").strip() or "Asia/Kolkata"
    DEFAULT_RADIUS_KM: float = float(os.getenv("DEFAULT_RADIUS_KM", "200") or "200")

    ADMIN_PASSCODE: str = os.getenv("ADMIN_PASSCODE", "").strip()
    SESSION_SECRET: str = os.getenv("SESSION_SECRET", "").strip() or secrets.token_hex(32)

    NOMINATIM_USER_AGENT: str = os.getenv(
        "NOMINATIM_USER_AGENT",
        "CyberEventRadar/1.0 (https://github.com/cyber-event-radar)"
    ).strip()

    APP_URL: str = os.getenv("APP_URL", "http://localhost:3000").strip()
    ALLOWED_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
        if origin.strip()
    ]
    for _extra_origin in (
        APP_URL,
        os.getenv("RENDER_EXTERNAL_URL", "").strip(),
        f"https://{os.getenv('RAILWAY_PUBLIC_DOMAIN', '').strip()}"
        if os.getenv("RAILWAY_PUBLIC_DOMAIN", "").strip()
        else "",
    ):
        if _extra_origin and _extra_origin != "MY_APP_URL" and _extra_origin not in ALLOWED_ORIGINS:
            ALLOWED_ORIGINS.append(_extra_origin)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
