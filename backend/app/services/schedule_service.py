from app.models import Group, ScheduleSlot, Subject, Teacher
from app.repositories import IRepository
from app.schemas.schedule import ScheduleSlotIn
from app.services.exceptions import ConflictError, NotFoundError

# day_of_week 1..6 (the schema checks the range), for messages people read.
DAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")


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

    def list_page(self, limit: int, offset: int) -> tuple[list[ScheduleSlot], int]:
        """One page of slots and the total number of slots."""
        return self.slots.list(limit=limit, offset=offset), self.slots.count()

    def get(self, slot_id: int) -> ScheduleSlot:
        slot = self.slots.get(slot_id)
        if slot is None:
            raise NotFoundError("Schedule slot", slot_id)
        return slot

    def get_group_week(self, group_id: int) -> list[ScheduleSlot]:
        if self.groups.get(group_id) is None:
            raise NotFoundError("Group", group_id)
        return self._by_time(self.slots.list(group_id=group_id))

    def get_teacher_week(self, teacher_id: int) -> list[ScheduleSlot]:
        if self.teachers.get(teacher_id) is None:
            raise NotFoundError("Teacher", teacher_id)
        return self._by_time(self.slots.list(teacher_id=teacher_id))

    def add_slot(self, data: ScheduleSlotIn) -> ScheduleSlot:
        group, subject, teacher = self._load_parts(data)
        self._ensure_can_teach(teacher)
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

    def update_slot(self, slot_id: int, data: ScheduleSlotIn) -> ScheduleSlot:
        slot = self.get(slot_id)
        group, subject, teacher = self._load_parts(data)
        # A class that already belongs to a deactivated teacher can still be edited or moved.
        if teacher.id != slot.teacher.id:
            self._ensure_can_teach(teacher)
        self._ensure_free(data, group, teacher, ignore_id=slot.id)
        slot.group = group
        slot.subject = subject
        slot.teacher = teacher
        slot.room = data.room
        slot.day_of_week = data.day_of_week
        slot.pair_number = data.pair_number
        return slot

    def delete_slot(self, slot_id: int) -> None:
        self.slots.delete(self.get(slot_id))

    def _load_parts(self, data: ScheduleSlotIn) -> tuple[Group, Subject, Teacher]:
        group = self.groups.get(data.group_id)
        if group is None:
            raise NotFoundError("Group", data.group_id)
        subject = self.subjects.get(data.subject_id)
        if subject is None:
            raise NotFoundError("Subject", data.subject_id)
        teacher = self.teachers.get(data.teacher_id)
        if teacher is None:
            raise NotFoundError("Teacher", data.teacher_id)
        return group, subject, teacher

    @staticmethod
    def _ensure_can_teach(teacher: Teacher) -> None:
        if not teacher.user.is_active:
            raise ConflictError(f"{teacher.full_name} is deactivated and can't get new classes")

    def _ensure_free(
        self,
        data: ScheduleSlotIn,
        group: Group,
        teacher: Teacher,
        ignore_id: int | None = None,
    ) -> None:
        """A group, a teacher and a room can each hold only one class per day and pair.

        `ignore_id` is the slot being edited: it must not clash with itself.
        """
        time = {"day_of_week": data.day_of_week, "pair_number": data.pair_number}
        when = f"on {DAY_NAMES[data.day_of_week - 1]}, pair {data.pair_number}"
        if self._is_taken(ignore_id, group_id=group.id, **time):
            raise ConflictError(f"Group '{group.name}' already has a class {when}")
        if self._is_taken(ignore_id, teacher_id=teacher.id, **time):
            raise ConflictError(f"{teacher.full_name} already teaches {when}")
        if self._is_taken(ignore_id, room=data.room, **time):
            raise ConflictError(f"Room {data.room} is already taken {when}")

    def _is_taken(self, ignore_id: int | None, **filters: int | str) -> bool:
        return any(slot.id != ignore_id for slot in self.slots.list(**filters))

    @staticmethod
    def _by_time(slots: list[ScheduleSlot]) -> list[ScheduleSlot]:
        return sorted(slots, key=lambda slot: (slot.day_of_week, slot.pair_number))
