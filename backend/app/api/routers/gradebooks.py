from fastapi import APIRouter, Depends, status

from app.api.deps import Gradebook, require_admin
from app.schemas.grade import GradebookOpen, GradeRead

router = APIRouter(prefix="/gradebooks", tags=["gradebooks"], dependencies=[Depends(require_admin)])


@router.post("", status_code=status.HTTP_201_CREATED)
def open_gradebook(data: GradebookOpen, gradebook: Gradebook) -> list[GradeRead]:
    """Open a sheet: one NOT_GRADED row per student of the group. Repeating it is harmless."""
    grades = gradebook.open_gradebook(
        data.group_id, data.subject_id, data.teacher_id, data.semester, data.type
    )
    return [GradeRead.from_grade(grade) for grade in grades]
