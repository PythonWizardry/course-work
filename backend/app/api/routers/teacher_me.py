from fastapi import APIRouter

from app.api.deps import CurrentTeacher
from app.schemas.teacher import TeacherRead

# Not in teachers.py: that router is admin-only. This is for the logged-in teacher.
router = APIRouter(prefix="/teachers/me", tags=["teacher: my profile"])


@router.get("")
def my_profile(teacher: CurrentTeacher) -> TeacherRead:
    """My record; its `id` is the `teacher_id` of the grades and classes assigned to me."""
    return TeacherRead.model_validate(teacher)
