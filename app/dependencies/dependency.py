"""app/dependencies/dependency.py
===================================
FastAPI dependency injection.

Pattern from DAMS: services receive dependencies via FastAPI Depends(),
not by instantiating them inside the function.

Usage in routes:
    from app.dependencies.dependency import get_note_repo, get_document_repo
    from app.repositories.repository import BaseRepository

    @router.get("/")
    def list_notes(repo: BaseRepository = Depends(get_note_repo)):
        return repo.get_all()

LEARN: Why Depends()?
  - Testable: you can override dependencies in tests (mock DB, mock LLM)
  - Reusable: any route can declare the same dependency
  - Clean: routes don't know HOW to create a repo, just that they need one
  - Same pattern used in DAMS: src/dependencies/
"""

from typing import AsyncGenerator
from fastapi import Depends
from langchain_core.language_models import BaseLanguageModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.models.document import Document
from app.repositories.repository import BaseRepository

# ─────────────────────────────────────────────────────────────────────────────
# Database session
# ─────────────────────────────────────────────────────────────────────────────

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yields a SQLAlchemy AsyncSession and closes it after the request."""
    async for session in get_db_session():
        yield session

# ─────────────────────────────────────────────────────────────────────────────
# Model-specific repositories (built from the generic BaseRepository)
# ─────────────────────────────────────────────────────────────────────────────
def get_document_repo(session: AsyncSession = Depends(get_db)) -> BaseRepository:
    """Provides a BaseRepository scoped to the Document model."""
    return BaseRepository(Document, session)


# ─────────────────────────────────────────────────────────────────────────────
# LLM
# ─────────────────────────────────────────────────────────────────────────────

def get_llm() -> BaseLanguageModel:
    """Return the configured LangChain LLM (OpenAI or Ollama).

    Routes/agents receive this via Depends — they don't need to know
    which provider is configured.
    """
    from app.core.llm_client import get_llm as _get_llm
    return _get_llm()
