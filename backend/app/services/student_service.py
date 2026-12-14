from typing import Any

from app.core.security import hash_password
from app.models import Grade, Group, Student, User, UserRole
from app.repositories import IRepository
from app.schemas.student import StudentCreate, StudentUpdate
from app.services.accounts import ensure_email_is_free, update_account
from app.services.exceptions import ConflictError, NotFoundError


class StudentService:
    """A student is a Student profile plus a linked User (the login account); kept in sync here."""

    def __init__(
        self,
        students: IRepository[Student],
        users: IRepository[User],
        groups: IRepository[Group],
        grades: IRepository[Grade],
    ) -> None:
        self.students = students
        self.users = users
        self.groups = groups
        self.grades = grades  # read only: may the student be deleted?

    def list_page(
        self,
        limit: int,
        offset: int,
        group_id: int | None = None,
        faculty: str | None = None,
        year_of_study: int | None = None,
    ) -> tuple[list[Student], int]:
        """One page of students (optionally filtered) and the total number of matches."""
        filters = self._student_filters(group_id, faculty, year_of_study)
        return self.students.list(limit=limit, offset=offset, **filters), self.students.count(
            **filters
        )

    def get(self, student_id: int) -> Student:
        student = self.students.get(student_id)
        if student is None:
            raise NotFoundError("Student", student_id)
        return student

    def create(self, data: StudentCreate) -> Student:
        ensure_email_is_free(self.users, data.email)
        self._ensure_record_book_is_free(data.record_book_no)
        group = self._get_group(data.group_id)
        user = User(
            email=data.email,
            password_hash=hash_password(data.password),
            role=UserRole.STUDENT,
        )
        student = Student(
            user=user,
            group=group,
            full_name=data.full_name,
            record_book_no=data.record_book_no,
        )
        # The user is saved together with the student (relationship cascade).
        return self.students.add(student)

    def update(self, student_id: int, data: StudentUpdate) -> Student:
        student = self.get(student_id)
        update_account(
            self.users,
            student.user,
            email=data.email,
            is_active=data.is_active,
            password=data.password,
        )
        if data.record_book_no != student.record_book_no:
            self._ensure_record_book_is_free(data.record_book_no)
        if data.group_id != student.group_id:
            student.group = self._get_group(data.group_id)
        student.full_name = data.full_name
        student.record_book_no = data.record_book_no
        return student

    def delete(self, student_id: int) -> None:
        student = self.get(student_id)
        # Checked first for a clear message; the DB foreign key would refuse it anyway (-> 409).
        if self.grades.count(student_id=student.id):
            raise ConflictError(
                f"Student '{student.full_name}' has grades; deactivate the student instead"
            )
        user = student.user
        self.students.delete(student)
        self.users.delete(user)

    def _student_filters(
        self, group_id: int | None, faculty: str | None, year_of_study: int | None
    ) -> dict[str, Any]:
        """Turn the API filters into repository filters on students.

        Faculty and year belong to the group, so first find the matching groups,
        then ask for students whose group_id is any of them.
        """
        group_filters = {"faculty": faculty, "year_of_study": year_of_study}
        group_filters = {name: value for name, value in group_filters.items() if value is not None}
        if not group_filters:
            return {} if group_id is None else {"group_id": group_id}
        group_ids = [group.id for group in self.groups.list(**group_filters)]
        if group_id is not None:
            group_ids = [id_ for id_ in group_ids if id_ == group_id]
        return {"group_id": group_ids}  # an empty list matches no students

    def _get_group(self, group_id: int) -> Group:
        group = self.groups.get(group_id)
        if group is None:
            raise NotFoundError("Group", group_id)
        return group

    def _ensure_record_book_is_free(self, record_book_no: str) -> None:
        if self.students.count(record_book_no=record_book_no):
            raise ConflictError(f"Record book number '{record_book_no}' is already used")
