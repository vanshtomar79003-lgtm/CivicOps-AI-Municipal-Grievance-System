import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.config import settings
from app.database import DB_STATE, SessionLocal, engine, init_db
from app.routers import admin, analytics, auth, chat, complaints
from app.seed import seed_database

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        init_db()
        db = SessionLocal()
        try:
            seed_database(db)
        finally:
            db.close()
        logger.info("Database initialized & demo seed verified (%s).", DB_STATE["engine_type"])
    except Exception as exc:
        logger.error("Startup DB error: %s", exc)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description=settings.DISCLAIMER,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RuntimeError)
async def runtime_error_handler(request: Request, exc: RuntimeError):
    if "database" in str(exc).lower():
        return JSONResponse(
            status_code=503,
            content={
                "detail": "Database service is temporarily unavailable. Please try again later.",
                "error_type": "database_unavailable",
            },
        )
    return JSONResponse(status_code=500, content={"detail": "An unexpected server error occurred."})


@app.get("/api/health")
def health_check():
    db_ok = True
    try:
        if settings.SIMULATE_DB_FAILURE:
            raise RuntimeError("Simulated DB outage")
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        db_ok = False
        db_err = str(exc)
    else:
        db_err = None

    return {
        "status": "ok" if db_ok else "degraded",
        "app_name": settings.APP_NAME,
        "tagline": "Report a Problem. Let AI Understand It. Get It to the Right Department. Track It Until Resolution.",
        "disclaimer": settings.DISCLAIMER,
        "database": {
            **DB_STATE,
            "reachable": db_ok,
            "error": db_err,
        },
        "ai": {
            "provider": "Google Gemini",
            "model": settings.GEMINI_MODEL,
            "mode": (
                "simulated_fallback" if settings.SIMULATE_AI_FAILURE
                else ("gemini" if settings.gemini_configured else "simulated")
            ),
            "gemini_configured": settings.gemini_configured,
            "note": (
                "Simulated AI outage active for testing."
                if settings.SIMULATE_AI_FAILURE
                else (
                    "Connected to Google Gemini API."
                    if settings.gemini_configured
                    else "GEMINI_API_KEY not set — running transparent rule-based simulated AI fallback."
                )
            ),
        },
    }


@app.get("/api/public/stats")
def public_stats():
    """Public landing-page counters (non-PII aggregates, clearly marked as demo)."""
    try:
        from app.tools.complaint_db_tool import ComplaintDatabaseTool
        db = SessionLocal()
        try:
            counts = ComplaintDatabaseTool.get_summary_counts(db)
            return {**counts, "is_demo_included": True}
        finally:
            db.close()
    except Exception:
        return {"total": 0, "resolved": 0, "escalated": 0, "pending": 0, "active_departments": 6, "error": "Stats unavailable"}


app.include_router(auth.router)
app.include_router(complaints.router)
app.include_router(chat.router)
app.include_router(admin.router)
app.include_router(analytics.router)
