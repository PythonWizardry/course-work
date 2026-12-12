from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import CurrentTeacher, Gradebook
from app.schemas.grade import TeacherGradeRead
from app.schemas.teacher import TeacherRead

# Not in teachers.py: that router is admin-only. This is for the logged-in teacher.
router = APIRouter(prefix="/teachers/me", tags=["teacher: my profile"])


@router.get("")
def my_profile(teacher: CurrentTeacher) -> TeacherRead:
    """My record; its `id` is the `teacher_id` of the grades and classes assigned to me."""
    return TeacherRead.model_validate(teacher)


@router.get("/grades")
def my_grades(
    teacher: CurrentTeacher,
    gradebook: Gradebook,
    subject_id: int | None = None,
    semester: Annotated[int | None, Query(ge=1, le=12)] = None,
) -> list[TeacherGradeRead]:
    """The grade rows assigned to me (the ones I may record), in every group."""
    grades = gradebook.get_teacher_grades(teacher.id, subject_id, semester)
    return [TeacherGradeRead.from_grade(grade) for grade in grades]
