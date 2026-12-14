from app.core.security import hash_password
from app.models import Grade, ScheduleSlot, Teacher, User, UserRole
from app.repositories import IRepository
from app.schemas.teacher import TeacherCreate, TeacherUpdate
from app.services.accounts import ensure_email_is_free, update_account
from app.services.exceptions import ConflictError, NotFoundError


class TeacherService:
    """A teacher is a Teacher profile plus a linked User (the login account); kept in sync here."""

    def __init__(
        self,
        teachers: IRepository[Teacher],
        users: IRepository[User],
        grades: IRepository[Grade],
        slots: IRepository[ScheduleSlot],
    ) -> None:
        self.teachers = teachers
        self.users = users
        self.grades = grades  # read only: may the teacher be deleted?
        self.slots = slots

    def list_page(self, limit: int, offset: int) -> tuple[list[Teacher], int]:
        """One page of teachers and the total number of teachers."""
        return self.teachers.list(limit=limit, offset=offset), self.teachers.count()

    def get(self, teacher_id: int) -> Teacher:
        teacher = self.teachers.get(teacher_id)
        if teacher is None:
            raise NotFoundError("Teacher", teacher_id)
        return teacher

    def create(self, data: TeacherCreate) -> Teacher:
        ensure_email_is_free(self.users, data.email)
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
        update_account(
            self.users,
            teacher.user,
            email=data.email,
            is_active=data.is_active,
            password=data.password,
        )
        teacher.full_name = data.full_name
        teacher.position = data.position
        teacher.department = data.department
        return teacher

    def delete(self, teacher_id: int) -> None:
        teacher = self.get(teacher_id)
        # Checked first for a clear message; the DB foreign keys would refuse it anyway (-> 409).
        used_by = []
        if self.grades.count(teacher_id=teacher.id):
            used_by.append("grades")
        if self.slots.count(teacher_id=teacher.id):
            used_by.append("classes in the schedule")
        if used_by:
            raise ConflictError(
                f"Teacher '{teacher.full_name}' has {' and '.join(used_by)}; "
                "deactivate the teacher instead"
            )
        user = teacher.user
        self.teachers.delete(teacher)
        self.users.delete(user)
