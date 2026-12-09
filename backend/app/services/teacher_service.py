from app.core.security import hash_password
from app.models import Teacher, User, UserRole
from app.repositories import IRepository
from app.schemas.teacher import TeacherCreate, TeacherUpdate
from app.services.exceptions import ConflictError, NotFoundError


class TeacherService:
    """A teacher is a Teacher profile plus a linked User (the login account); kept in sync here."""

    def __init__(self, teachers: IRepository[Teacher], users: IRepository[User]) -> None:
        self.teachers = teachers
        self.users = users

    def list_page(self, limit: int, offset: int) -> tuple[list[Teacher], int]:
        """One page of teachers and the total number of teachers."""
        return self.teachers.list(limit=limit, offset=offset), self.teachers.count()

    def get(self, teacher_id: int) -> Teacher:
        teacher = self.teachers.get(teacher_id)
        if teacher is None:
            raise NotFoundError("Teacher", teacher_id)
        return teacher

    def create(self, data: TeacherCreate) -> Teacher:
        self._ensure_email_is_free(data.email)
        user = User(
            email=data.email,
            password_hash=hash_password(data.password),
            role=UserRole.TEACHER,
        )
        teacher = Teacher(
            user=user,
            full_name=data.full_name,
            position=data.position,
            department=data.department,
        )
        # The user is saved together with the teacher (relationship cascade).
        return self.teachers.add(teacher)

    def update(self, teacher_id: int, data: TeacherUpdate) -> Teacher:
        teacher = self.get(teacher_id)
        if data.email != teacher.user.email:
            self._ensure_email_is_free(data.email)
            teacher.user.email = data.email
        if data.is_active is not None:
            teacher.user.is_active = data.is_active
        if data.password is not None:
            teacher.user.password_hash = hash_password(data.password)
        teacher.full_name = data.full_name
        teacher.position = data.position
        teacher.department = data.department
        return teacher

    def delete(self, teacher_id: int) -> None:
        teacher = self.get(teacher_id)
        user = teacher.user
        # If grades or schedule slots reference the teacher, the first delete fails with an
        # IntegrityError (-> 409) and the user is left untouched.
        self.teachers.delete(teacher)
        self.users.delete(user)

    def _ensure_email_is_free(self, email: str) -> None:
        if self.users.count(email=email):
            raise ConflictError(f"Email '{email}' is already used by another account")
