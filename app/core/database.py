"""app/core/database.py
========================
SQLAlchemy asynchronous database engine with pgvector.
"""

import os
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import text
from app.models.base import Base

# Must import all models so Base.metadata.create_all discovers them
import app.models.document

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/smartdocs")

engine = create_async_engine(DATABASE_URL, echo=False)

# Session factory for dependencies
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)

async def init_db():
    """Create pgvector extension and all tables."""
    async with engine.begin() as conn:
        # pgvector must be enabled before creating tables with Vector columns
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)

async def get_db_session() -> AsyncSession:
    """Dependency injection for database sessions."""
    async with AsyncSessionLocal() as session:
        yield session
