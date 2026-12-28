"""
EduPilot AI – Async Database Engine & Session Factory
"""

from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

def _normalize_database_url(url: str) -> str:
    """Accept plain postgres:// URLs (Neon/Supabase/Render free tiers) and
    convert them to the asyncpg driver SQLAlchemy async requires."""
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+asyncpg://" + url[len("postgresql://"):]
    # asyncpg does not accept libpq-style sslmode query params
    url = url.replace("?sslmode=require", "?ssl=require").replace(
        "&sslmode=require", "&ssl=require"
    )
    return url


DATABASE_URL = _normalize_database_url(settings.database_url)
_is_sqlite = DATABASE_URL.startswith("sqlite")

# ── Async engine ─────────────────────────────────────────────────────────────
engine = create_async_engine(
    DATABASE_URL,
    echo=settings.debug,
    pool_pre_ping=True,
    # QueuePool sizing args are invalid for SQLite's SingletonThreadPool
    **({} if _is_sqlite else {"pool_size": 5, "max_overflow": 10}),
)

# ── Session factory ──────────────────────────────────────────────────────────
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


# ── Declarative base ─────────────────────────────────────────────────────────
class Base(DeclarativeBase):
    pass


# ── Dependency ───────────────────────────────────────────────────────────────
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency that yields a database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
