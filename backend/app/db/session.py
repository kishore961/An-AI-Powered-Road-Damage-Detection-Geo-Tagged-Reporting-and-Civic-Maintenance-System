"""SQLAlchemy engine and session factory for PostgreSQL."""

from collections.abc import Generator
import os
from pathlib import Path
import sys

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


def _configure_windows_libpq() -> None:
    """On Windows, prefer PostgreSQL's signed libpq.dll if psycopg_binary is blocked."""
    if sys.platform != "win32":
        return

    pg_root = Path(r"C:\Program Files\PostgreSQL")
    if not pg_root.exists():
        return

    # Pick the newest installed PostgreSQL version that contains bin\libpq.dll
    candidates = sorted(
        (p / "bin" for p in pg_root.iterdir() if p.is_dir() and (p / "bin" / "libpq.dll").exists()),
        reverse=True,
    )
    if not candidates:
        return

    pg_bin = str(candidates[0])
    current_path = os.environ.get("PATH", "")
    if pg_bin.lower() not in current_path.lower():
        os.environ["PATH"] = f"{pg_bin};{current_path}"
    if hasattr(os, "add_dll_directory"):
        os.add_dll_directory(pg_bin)
    # Use psycopg's pure-Python wrapper backed by the signed PostgreSQL libpq.dll
    os.environ.setdefault("PSYCOPG_IMPL", "python")


def _build_engine() -> Engine:
    _configure_windows_libpq()
    settings = get_settings()
    return create_engine(
        settings.database_url,
        pool_pre_ping=True,  # Automatically detects dropped connections
        pool_size=5,
        max_overflow=10,
        future=True,
    )


engine: Engine = _build_engine()

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
    class_=Session,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a database session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connection() -> tuple[bool, str]:
    """Run a lightweight SELECT 1 query to verify PostgreSQL connectivity."""
    try:
        with engine.connect() as connection:
            version = connection.execute(text("SELECT version()")).scalar_one()
            return True, str(version)
    except Exception as exc:
        # Return only the error class and message without leaking credentials
        return False, f"{type(exc).__name__}: {exc}"
