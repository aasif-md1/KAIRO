"""Database configuration and session management using SQLAlchemy 2."""

from collections.abc import AsyncGenerator
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from kairo_api.config import settings


def build_async_engine_kwargs(raw_url: str) -> tuple[str, dict[str, Any]]:
    """Normalize PostgreSQL/Neon URLs for SQLAlchemy asyncpg and configure SSL/pooling."""
    url = raw_url.strip()
    kwargs: dict[str, Any] = {"echo": False, "future": True}

    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]

    if url.startswith("postgresql://"):
        url = "postgresql+asyncpg://" + url[len("postgresql://"):]

    if url.startswith("postgresql+asyncpg://"):
        parsed = urlparse(url)
        query = parse_qs(parsed.query, keep_blank_values=True)
        ssl_mode = query.pop("sslmode", [None])[0]
        query.pop("channel_binding", None)
        if ssl_mode in ("require", "verify-ca", "verify-full") or (
            parsed.hostname and "neon.tech" in parsed.hostname
        ):
            kwargs["connect_args"] = {"ssl": "require"}
        new_query = urlencode(query, doseq=True)
        url = urlunparse(parsed._replace(query=new_query))
        kwargs["pool_pre_ping"] = True
        kwargs["pool_recycle"] = 300

    return url, kwargs


# Engine setup
_db_url, _engine_kwargs = build_async_engine_kwargs(settings.DATABASE_URL)
engine = create_async_engine(_db_url, **_engine_kwargs)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    """Declarative Base class for all SQLAlchemy models."""
    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency that yields a database session per request."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
