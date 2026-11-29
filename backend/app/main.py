"""FastAPI entrypoint for Cyber Event Radar."""
from collections import defaultdict
from contextlib import asynccontextmanager
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.app.api.routes import (
    auth,
    dashboard,
    events,
    locations,
    notifications,
    search,
    settings as settings_routes,
)
from backend.app.config import settings
from backend.app.database import init_db
from backend.app.scheduler.jobs import get_scheduler_status, start_scheduler, stop_scheduler
from backend.app.services.groq_service import get_active_groq_model
from backend.app.utils.logger import get_logger

logger = get_logger("main")

# Simple sliding-window in-memory rate limiter for heavy mutation routes
_RATE_BUCKETS: dict[str, list[float]] = defaultdict(list)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    start_scheduler()
    logger.info("Cyber Event Radar backend started")
    try:
        yield
    finally:
        stop_scheduler()
        logger.info("Cyber Event Radar backend stopped")


app = FastAPI(
    title="Cyber Event Radar API",
    description="Autonomous AI-powered cybersecurity event discovery, verification, and notification backend.",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Admin-Passcode", "X-Gmail-Access-Token"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception(f"Unhandled error on {request.method} {request.url.path}: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": f"Internal server error ({type(exc).__name__}): {str(exc)[:200]}"},
    )


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    # Rate-limit expensive search/email triggers (max 15 requests/min per IP)
    if request.method == "POST" and request.url.path in (
        "/api/search/run",
        "/api/notifications/test",
        "/api/notifications/send-digest",
    ):
        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        bucket = [t for t in _RATE_BUCKETS[client_ip] if now - t < 60.0]
        if len(bucket) >= 15:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please wait before retrying."},
            )
        bucket.append(now)
        _RATE_BUCKETS[client_ip] = bucket

    try:
        response = await call_next(request)
    except Exception as exc:
        logger.exception(f"Request error on {request.method} {request.url.path}: {exc}")
        response = JSONResponse(
            status_code=500,
            content={"detail": f"Internal server error ({type(exc).__name__}): {str(exc)[:200]}"},
        )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "groq_configured": bool(settings.GROQ_API_KEY),
        "groq_model": get_active_groq_model(),
        "scheduler": get_scheduler_status(),
    }


app.include_router(auth.router)
app.include_router(events.router)
app.include_router(search.router)
app.include_router(locations.router)
app.include_router(notifications.router)
app.include_router(settings_routes.router)
app.include_router(dashboard.router)
