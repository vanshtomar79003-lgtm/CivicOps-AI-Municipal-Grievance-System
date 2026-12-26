import logging
from typing import Generator
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from app.config import settings

logger = logging.getLogger(__name__)

Base = declarative_base()

# Runtime metadata surfaced via /api/health and UI banner
DB_STATE = {
    "engine_type": "unknown",
    "is_fallback": False,
    "status": "initializing",
    "detail": "",
}


def _build_engine():
    db_url = settings.DATABASE_URL.strip()
    is_sqlite_url = db_url.startswith("sqlite")

    if not is_sqlite_url:
        try:
            pg_engine = create_engine(
                db_url,
                pool_pre_ping=True,
                pool_size=5,
                max_overflow=10,
                connect_args={"connect_timeout": 3},
            )
            with pg_engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            DB_STATE.update({
                "engine_type": "postgresql",
                "is_fallback": False,
                "status": "connected",
                "detail": "Connected to PostgreSQL database.",
            })
            logger.info("Connected to PostgreSQL database.")
            return pg_engine
        except Exception as exc:
            logger.warning("PostgreSQL unavailable (%s).", exc)
            if not settings.ALLOW_SQLITE_FALLBACK:
                DB_STATE.update({
                    "engine_type": "postgresql",
                    "is_fallback": False,
                    "status": "error",
                    "detail": f"PostgreSQL connection failed: {exc}",
                })
                raise
            sqlite_url = f"sqlite:///{settings.SQLITE_FALLBACK_PATH}"
            logger.warning(
                "Falling back to local SQLite demo database at %s. "
                "Start PostgreSQL (docker-compose up -d) to use PostgreSQL.",
                settings.SQLITE_FALLBACK_PATH,
            )
            fallback_engine = create_engine(
                sqlite_url,
                connect_args={"check_same_thread": False},
            )
            DB_STATE.update({
                "engine_type": "sqlite_fallback",
                "is_fallback": True,
                "status": "connected_fallback",
                "detail": (
                    "PostgreSQL server not detected locally; running on local SQLite fallback "
                    "for demo/development. PostgreSQL schema is ready in database/schema.sql "
                    "and docker-compose.yml."
                ),
            })
            return fallback_engine

    sqlite_engine = create_engine(db_url, connect_args={"check_same_thread": False})
    DB_STATE.update({
        "engine_type": "sqlite",
        "is_fallback": True,
        "status": "connected",
        "detail": "Connected to configured SQLite database.",
    })
    return sqlite_engine


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    if settings.SIMULATE_DB_FAILURE:
        raise RuntimeError("Simulated database outage enabled for testing.")
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    # Ensure models are imported before create_all
    from app import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
