from app.repositories.base import IRepository
from app.repositories.sqlalchemy_repository import SqlAlchemyRepository

__all__ = ["IRepository", "SqlAlchemyRepository"]
