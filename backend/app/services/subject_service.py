from app.models import Subject
from app.repositories import IRepository
from app.schemas.subject import SubjectIn
from app.services.exceptions import ConflictError, NotFoundError


class SubjectService:
    def __init__(self, subjects: IRepository[Subject]) -> None:
        self.subjects = subjects

    def list_page(self, limit: int, offset: int) -> tuple[list[Subject], int]:
        """One page of subjects and the total number of subjects."""
        return self.subjects.list(limit=limit, offset=offset), self.subjects.count()

    def get(self, subject_id: int) -> Subject:
        subject = self.subjects.get(subject_id)
        if subject is None:
            raise NotFoundError("Subject", subject_id)
        return subject

    def create(self, data: SubjectIn) -> Subject:
        self._ensure_name_is_free(data.name)
        return self.subjects.add(Subject(**data.model_dump()))

    def update(self, subject_id: int, data: SubjectIn) -> Subject:
        subject = self.get(subject_id)
        if data.name != subject.name:
            self._ensure_name_is_free(data.name)
        for field, value in data.model_dump().items():
            setattr(subject, field, value)
        return subject

    def delete(self, subject_id: int) -> None:
        # If grades or schedule slots use the subject, the DB foreign key rejects the
        # delete and the IntegrityError handler turns it into a 409.
        self.subjects.delete(self.get(subject_id))

    def _ensure_name_is_free(self, name: str) -> None:
        if self.subjects.count(name=name):
            raise ConflictError(f"Subject '{name}' already exists")
