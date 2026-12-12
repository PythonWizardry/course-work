from fastapi import APIRouter

from app.api.deps import CurrentStudent, Gradebook
from app.schemas.grade import StudentGradeRead, StudentGradesRead
from app.schemas.student import StudentRead

# Not in students.py: that router is admin-only. These are for the logged-in student.
router = APIRouter(prefix="/students/me", tags=["student: my records"])


@router.get("")
def my_profile(student: CurrentStudent) -> StudentRead:
    """My record: name, record book number, group, average and number of debts."""
    return StudentRead.model_validate(student)


@router.get("/grades")
def my_grades(student: CurrentStudent, gradebook: Gradebook) -> StudentGradesRead:
    """All my grades, with my average and my number of academic debts."""
    summary = gradebook.get_student_summary(student.id)
    return StudentGradesRead(
        average_grade=summary.student.average_grade,
        debts_count=summary.student.debts_count,
        grades=[StudentGradeRead.from_grade(g) for g in summary.grades],
    )


@router.get("/debts")
def my_debts(student: CurrentStudent, gradebook: Gradebook) -> list[StudentGradeRead]:
    """My academic debts: grades in the DEBT or COMMISSION state."""
    return [StudentGradeRead.from_grade(g) for g in gradebook.get_student_summary(student.id).debts]
