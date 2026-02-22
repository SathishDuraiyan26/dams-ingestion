"""app/repositories/repository.py
===================================
Single generic BaseRepository — works for ANY SQLAlchemy model.

Methods:
  save(instance)              → insert or update by PK
  get_all(sort_by, reverse)   → all records
  get_by_id(pk)               → single record or None
  delete(pk)                  → True/False
  count()                     → total records
  filter(**kwargs)            → equality filter
  search_text(query, fields)  → keyword search across fields
"""

from __future__ import annotations

from typing import Any, TypeVar, Sequence
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, delete

T = TypeVar("T")


class BaseRepository:
    """Generic repository — model-agnostic async CRUD.
    
    Usage:
        repo = BaseRepository(Note, session)
        items = await repo.get_all()
    """

    def __init__(self, model_class: type, session: AsyncSession):
        self.model_class = model_class
        self.pk_field = model_class.__pk__
        self._session = session

    # ── WRITE ─────────────────────────────────────────────────────────────────

    async def save(self, instance: T) -> T:
        """Insert or update a model instance. PK must already be set on the instance."""
        self._session.add(instance)
        await self._session.commit()
        await self._session.refresh(instance)
        return instance

    async def delete(self, pk: Any) -> bool:
        """Delete by primary key. Returns True if deleted, False if not found."""
        pk_col = getattr(self.model_class, self.pk_field)
        stmt = delete(self.model_class).where(pk_col == pk)
        result = await self._session.execute(stmt)
        await self._session.commit()
        return result.rowcount > 0

    # ── READ ──────────────────────────────────────────────────────────────────

    async def get_all(self, sort_by: str | None = None, reverse: bool = True) -> Sequence[T]:
        """Return all records, optionally sorted by a field."""
        stmt = select(self.model_class)
        if sort_by:
            col = getattr(self.model_class, sort_by)
            stmt = stmt.order_by(col.desc() if reverse else col.asc())
            
        result = await self._session.execute(stmt)
        return result.scalars().all()

    async def get_by_id(self, pk: Any) -> T | None:
        """Return a single record by PK, or None."""
        pk_col = getattr(self.model_class, self.pk_field)
        stmt = select(self.model_class).where(pk_col == pk)
        result = await self._session.execute(stmt)
        return result.scalars().first()

    async def count(self) -> int:
        """Total number of records."""
        stmt = select(func.count()).select_from(self.model_class)
        result = await self._session.execute(stmt)
        return result.scalar() or 0

    async def filter(self, **kwargs) -> Sequence[T]:
        """Simple equality filter."""
        stmt = select(self.model_class)
        for k, v in kwargs.items():
            if hasattr(self.model_class, k):
                stmt = stmt.where(getattr(self.model_class, k) == v)
        result = await self._session.execute(stmt)
        return result.scalars().all()

    async def search_text(self, query: str, fields: list[str]) -> Sequence[T]:
        """Keyword search across specified string fields (case-insensitive)."""
        q = f"%{query}%"
        conditions = [getattr(self.model_class, f).ilike(q) for f in fields if hasattr(self.model_class, f)]
        
        if not conditions:
            return []
            
        stmt = select(self.model_class).where(or_(*conditions))
        result = await self._session.execute(stmt)
        return result.scalars().all()
