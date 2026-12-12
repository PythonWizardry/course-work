from app.models import Group, ScheduleSlot, Subject, Teacher
from app.repositories import IRepository
from app.schemas.schedule import ScheduleSlotIn
from app.services.exceptions import ConflictError, NotFoundError


class ScheduleService:
    """Builds the class schedule and refuses slots that clash with existing ones."""

    def __init__(
        self,
        slots: IRepository[ScheduleSlot],
        groups: IRepository[Group],
        subjects: IRepository[Subject],
        teachers: IRepository[Teacher],
    ) -> None:
        self.slots = slots
        self.groups = groups
        self.subjects = subjects
        self.teachers = teachers

    def add_slot(self, data: ScheduleSlotIn) -> ScheduleSlot:
        group = self.groups.get(data.group_id)
        if group is None:
            raise NotFoundError("Group", data.group_id)
        subject = self.subjects.get(data.subject_id)
        if subject is None:
            raise NotFoundError("Subject", data.subject_id)
        teacher = self.teachers.get(data.teacher_id)
        if teacher is None:
            raise NotFoundError("Teacher", data.teacher_id)

        self._ensure_free(data, group, teacher)
        return self.slots.add(
            ScheduleSlot(
                group=group,
                subject=subject,
                teacher=teacher,
                room=data.room,
                day_of_week=data.day_of_week,
                pair_number=data.pair_number,
            )
        )

    def _ensure_free(self, data: ScheduleSlotIn, group: Group, teacher: Teacher) -> None:
        """A group, a teacher and a room can each hold only one class per day and pair."""
        time = {"day_of_week": data.day_of_week, "pair_number": data.pair_number}
        when = f"on day {data.day_of_week}, pair {data.pair_number}"
        if self.slots.count(group_id=group.id, **time):
            raise ConflictError(f"Group '{group.name}' already has a class {when}")
        if self.slots.count(teacher_id=teacher.id, **time):
            raise ConflictError(f"{teacher.full_name} already teaches {when}")
        if self.slots.count(room=data.room, **time):
            raise ConflictError(f"Room {data.room} is already taken {when}")
