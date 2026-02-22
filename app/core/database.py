"""app/core/database.py
========================
SQLAlchemy asynchronous database engine with pgvector.
"""

import os
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import text
import urllib.parse
from app.models.base import Base

# Must import all models so Base.metadata.create_all discovers them
import app.models.document

user = os.getenv("POSTGRES_USER")
password = os.getenv("POSTGRES_PASSWORD")
host = os.getenv("POSTGRES_HOST")
port = os.getenv("POSTGRES_PORT")
db_name = os.getenv("POSTGRES_DB")

# URL-encode the password to handle special characters like '@'
encoded_password = urllib.parse.quote_plus(password)
DATABASE_URL = os.getenv("DATABASE_URL", f"postgresql+asyncpg://{user}:{encoded_password}@{host}:{port}/{db_name}")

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
