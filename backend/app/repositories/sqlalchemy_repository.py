import builtins
from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models import Base
from app.repositories.base import IRepository


class SqlAlchemyRepository[T: Base](IRepository[T]):
    """Repository (Pure Fabrication): generic SQLAlchemy implementation for any model."""

    def __init__(self, session: Session, model: type[T]) -> None:
        self.session = session
        self.model = model

    def get(self, id: int) -> T | None:
        return self.session.get(self.model, id)

    def list(self, limit: int | None = None, offset: int = 0, **filters: Any) -> builtins.list[T]:
        # Ordered by primary key, so pages are stable between calls.
        query = (
            self._filtered(select(self.model), filters)
            .order_by(*self.model.__mapper__.primary_key)
            .limit(limit)
            .offset(offset)
        )
        return builtins.list(self.session.scalars(query))

    def count(self, **filters: Any) -> int:
        query = self._filtered(select(func.count()).select_from(self.model), filters)
        return self.session.scalar(query) or 0

    def add(self, entity: T) -> T:
        self.session.add(entity)
        # flush sends the INSERT inside the current transaction, so the id is assigned;
        # committing is the job of the request-scoped session (get_db).
        self.session.flush()
        return entity

    def delete(self, entity: T) -> None:
        self.session.delete(entity)
        # flush now, so a foreign-key violation surfaces here and not later at commit.
        self.session.flush()

    def _filtered(self, query: Select, filters: dict[str, Any]) -> Select:
        """Add one condition per filter: `column = value`, or `column IN (...)` for a list."""
        for name, value in filters.items():
            column = getattr(self.model, name)
            if isinstance(value, list | tuple | set):
                query = query.where(column.in_(value))
            else:
                query = query.where(column == value)
        return query
