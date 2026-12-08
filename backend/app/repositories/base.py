import builtins
from abc import ABC, abstractmethod
from typing import Any


class IRepository[T](ABC):
    """Repository interface: services depend on this, not on SQLAlchemy (DIP)."""

    @abstractmethod
    def get(self, id: int) -> T | None:
        """Return the entity with this primary key, or None."""

    # `builtins.list`, because inside the class `list` is the method below.
    @abstractmethod
    def list(self, **filters: Any) -> builtins.list[T]:
        """Return entities whose attributes equal the given values, e.g. list(group_id=3)."""

    @abstractmethod
    def add(self, entity: T) -> T:
        """Stage a new entity and return it with its id assigned. Does not commit."""
