from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from .settings import get_settings


def _build_engine(database_url: str | None) -> Engine | None:
    if not database_url:
        return None

    connect_args = {}
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    return create_engine(database_url, future=True, pool_pre_ping=True, connect_args=connect_args)


settings = get_settings()
engine = _build_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, future=True) if engine else None


def get_optional_session() -> Session | None:
    if SessionLocal is None:
        return None
    return SessionLocal()


def session_scope() -> Generator[Session, None, None]:
    if SessionLocal is None:
        raise RuntimeError("Database URL is not configured")

    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
