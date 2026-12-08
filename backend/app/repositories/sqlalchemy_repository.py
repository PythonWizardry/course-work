import builtins
from typing import Any

from sqlalchemy import select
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

    def list(self, **filters: Any) -> builtins.list[T]:
        # Ordered by primary key, so results are stable between calls.
        query = select(self.model).filter_by(**filters).order_by(*self.model.__mapper__.primary_key)
        return builtins.list(self.session.scalars(query))

    def add(self, entity: T) -> T:
        self.session.add(entity)
        # flush sends the INSERT inside the current transaction, so the id is assigned;
        # committing is the job of the request-scoped session (get_db).
        self.session.flush()
        return entity
