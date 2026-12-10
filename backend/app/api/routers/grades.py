from fastapi import APIRouter

from app.api.deps import CurrentTeacher, Gradebook
from app.schemas.grade import GradeRead, GradeRecord

router = APIRouter(prefix="/grades", tags=["grades"])


@router.put("/{grade_id}")
def record_grade(
    grade_id: int, data: GradeRecord, teacher: CurrentTeacher, gradebook: Gradebook
) -> GradeRead:
    """Record a score (first grading or retake). Only the teacher assigned to the row may."""
    grade = gradebook.record_grade(grade_id, teacher.id, data.score)
    return GradeRead.from_grade(grade)
