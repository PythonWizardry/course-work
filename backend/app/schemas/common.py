from pydantic import BaseModel


class Page[T](BaseModel):
    """One page of a list endpoint; `total` is the count over all pages."""

    items: list[T]
    total: int
    limit: int
    offset: int
