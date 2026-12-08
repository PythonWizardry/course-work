"""Demo data for development.

Run from `backend/`:  uv run python -m app.seed [--reset]

Note: students.average_grade / debts_count are left empty here. They are maintained by the
grade observers (Phase 5); then the seed will record grades through GradebookFacade.
"""

import argparse
import random
from decimal import Decimal
from itertools import product

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import (
    AssessmentType,
    Base,
    Grade,
    GradeStatus,
    Group,
    ScheduleSlot,
    Student,
    Subject,
    SystemSetting,
    Teacher,
    User,
    UserRole,
)

PASS_THRESHOLD = 60
STUDENTS_PER_GROUP = 10
SLOTS_PER_SUBJECT = 2  # classes per week for each subject of a group

ADMIN_EMAIL = "admin@example.edu"
ADMIN_PASSWORD = "admin123"
TEACHER_PASSWORD = "teacher123"
STUDENT_PASSWORD = "student123"

FACULTY = "Institute of Computer Science and Information Technologies"

SUBJECTS = [  # (name, ECTS credits)
    ("Programming", "6.0"),
    ("Databases", "5.0"),
    ("Operating Systems", "5.0"),
    ("Web Technologies", "5.0"),
    ("Discrete Mathematics", "4.0"),
    ("Computer Networks", "4.0"),
    ("Software Design Patterns", "4.0"),
    ("Linear Algebra", "3.0"),
]

TEACHERS = [  # (login, full name, position, department); email = login@example.edu
    ("o.kovalenko", "Oleh Kovalenko", "Professor", "Software Engineering"),
    ("i.melnyk", "Iryna Melnyk", "Associate Professor", "Software Engineering"),
    ("a.shevchenko", "Andrii Shevchenko", "Associate Professor", "Information Systems"),
    ("n.bondarenko", "Nataliia Bondarenko", "Senior Lecturer", "Applied Mathematics"),
    ("t.hnatiuk", "Taras Hnatiuk", "Assistant", "Information Systems"),
]

GROUPS = [  # (name, specialty, year of study)
    ("KN-11", "Computer Science", 1),
    ("KN-21", "Computer Science", 2),
    ("PZ-31", "Software Engineering", 3),
    ("PZ-41", "Software Engineering", 4),
]

# What each group studies and who teaches it: used for both the schedule and the grades.
CURRICULUM = {
    "KN-11": [
        ("Programming", "o.kovalenko"),
        ("Discrete Mathematics", "n.bondarenko"),
        ("Linear Algebra", "n.bondarenko"),
        ("Web Technologies", "t.hnatiuk"),
    ],
    "KN-21": [
        ("Programming", "o.kovalenko"),
        ("Databases", "i.melnyk"),
        ("Operating Systems", "a.shevchenko"),
        ("Discrete Mathematics", "n.bondarenko"),
    ],
    "PZ-31": [
        ("Software Design Patterns", "i.melnyk"),
        ("Databases", "i.melnyk"),
        ("Computer Networks", "a.shevchenko"),
        ("Web Technologies", "t.hnatiuk"),
    ],
    "PZ-41": [
        ("Software Design Patterns", "o.kovalenko"),
        ("Operating Systems", "a.shevchenko"),
        ("Computer Networks", "t.hnatiuk"),
        ("Web Technologies", "i.melnyk"),
    ],
}

ROOMS = ["101", "102", "203", "305"]
DAYS = range(1, 6)  # Monday..Friday
PAIRS = range(1, 5)  # pairs 1..4

FIRST_NAMES = [
    "Andrii", "Bohdan", "Dmytro", "Ivan", "Maksym", "Oleksandr", "Roman", "Yurii",
    "Anna", "Daryna", "Kateryna", "Mariia", "Olena", "Sofiia", "Viktoriia", "Yuliia",
]  # fmt: skip
LAST_NAMES = [
    "Boiko", "Hrytsenko", "Kravets", "Lysenko", "Moroz",
    "Oliinyk", "Pavlenko", "Savchuk", "Tkachenko", "Yaremchuk",
]  # fmt: skip


def seed_settings(session: Session) -> None:
    session.add_all(
        [
            SystemSetting(
                key="pass_threshold",
                value=str(PASS_THRESHOLD),
                description="Minimum score (0-100) to pass a credit or exam",
            ),
            SystemSetting(
                key="average_strategy",
                value="credit_weighted",
                description="Average grade formula: simple | credit_weighted | semester",
            ),
        ]
    )


def seed_admin(session: Session, password_hash: str) -> None:
    session.add(User(email=ADMIN_EMAIL, password_hash=password_hash, role=UserRole.ADMIN))


def seed_subjects(session: Session) -> dict[str, Subject]:
    subjects = {name: Subject(name=name, ects_credits=Decimal(ects)) for name, ects in SUBJECTS}
    session.add_all(subjects.values())
    return subjects


def seed_teachers(session: Session, password_hash: str) -> dict[str, Teacher]:
    teachers = {
        login: Teacher(
            user=User(
                email=f"{login}@example.edu", password_hash=password_hash, role=UserRole.TEACHER
            ),
            full_name=full_name,
            position=position,
            department=department,
        )
        for login, full_name, position, department in TEACHERS
    }
    session.add_all(teachers.values())
    return teachers


def seed_groups_with_students(
    session: Session, rng: random.Random, password_hash: str
) -> dict[str, Group]:
    # Unique (first, last) pairs, so every student gets a unique email.
    names = rng.sample(list(product(FIRST_NAMES, LAST_NAMES)), len(GROUPS) * STUDENTS_PER_GROUP)
    groups: dict[str, Group] = {}
    number = 1
    for name, specialty, year in GROUPS:
        group = Group(name=name, faculty=FACULTY, specialty=specialty, year_of_study=year)
        for _ in range(STUDENTS_PER_GROUP):
            first, last = names[number - 1]
            group.students.append(
                Student(
                    user=User(
                        email=f"{first}.{last}@student.example.edu".lower(),
                        password_hash=password_hash,
                        role=UserRole.STUDENT,
                    ),
                    full_name=f"{first} {last}",
                    record_book_no=f"RB-{number:04d}",
                )
            )
            number += 1
        groups[name] = group
    session.add_all(groups.values())
    return groups


def seed_schedule(
    session: Session,
    groups: dict[str, Group],
    subjects: dict[str, Subject],
    teachers: dict[str, Teacher],
) -> None:
    """Place every class in the first free (pair, day, room): no group/teacher/room clashes."""
    busy: set[tuple[str, str, int, int]] = set()  # (kind, who, day, pair)
    for group_name, items in CURRICULUM.items():
        for subject_name, teacher_login in items:
            for _ in range(SLOTS_PER_SUBJECT):
                day, pair, room = next(
                    (day, pair, room)
                    for pair in PAIRS
                    for day in DAYS
                    for room in ROOMS
                    if {
                        ("group", group_name, day, pair),
                        ("teacher", teacher_login, day, pair),
                        ("room", room, day, pair),
                    }.isdisjoint(busy)
                )
                busy |= {
                    ("group", group_name, day, pair),
                    ("teacher", teacher_login, day, pair),
                    ("room", room, day, pair),
                }
                session.add(
                    ScheduleSlot(
                        group=groups[group_name],
                        subject=subjects[subject_name],
                        teacher=teachers[teacher_login],
                        room=room,
                        day_of_week=day,
                        pair_number=pair,
                    )
                )


def random_result(rng: random.Random, finished: bool) -> tuple[GradeStatus, int | None, int]:
    """A (status, score, attempt) that follows the grade state transitions."""
    if not finished and rng.random() < 0.25:
        return GradeStatus.NOT_GRADED, None, 1
    roll = rng.random()
    if roll < 0.75:  # passed on the first attempt
        return GradeStatus.PASSED, rng.randint(PASS_THRESHOLD, 100), 1
    if roll < 0.85:  # failed, retake not taken yet
        return GradeStatus.DEBT, rng.randint(25, PASS_THRESHOLD - 1), 1
    if roll < 0.95:  # failed, then passed the retake with the teacher
        return GradeStatus.PASSED, rng.randint(PASS_THRESHOLD, 80), 2
    # failed the retake too: goes to a commission
    return GradeStatus.COMMISSION, rng.randint(30, PASS_THRESHOLD - 1), 2


def seed_grades(
    session: Session,
    rng: random.Random,
    groups: dict[str, Group],
    subjects: dict[str, Subject],
    teachers: dict[str, Teacher],
) -> None:
    """Current (autumn) semester is in progress; the previous one is finished."""
    for group_name, items in CURRICULUM.items():
        group = groups[group_name]
        current = 2 * group.year_of_study - 1
        semesters = [(current - 1, True), (current, False)] if current > 1 else [(current, False)]
        for semester, finished in semesters:
            for student in group.students:
                for subject_name, teacher_login in items:
                    subject = subjects[subject_name]
                    status, score, attempt = random_result(rng, finished)
                    session.add(
                        Grade(
                            student=student,
                            subject=subject,
                            teacher=teachers[teacher_login],
                            type=AssessmentType.EXAM
                            if subject.ects_credits >= 5
                            else AssessmentType.CREDIT,
                            semester=semester,
                            score=score,
                            attempt=attempt,
                            status=status,
                        )
                    )


def seed(session: Session) -> None:
    rng = random.Random(42)  # fixed seed: the same demo data on every run

    # argon2 is slow on purpose, so each password is hashed once and reused per role.
    seed_settings(session)
    seed_admin(session, hash_password(ADMIN_PASSWORD))
    subjects = seed_subjects(session)
    teachers = seed_teachers(session, hash_password(TEACHER_PASSWORD))
    groups = seed_groups_with_students(session, rng, hash_password(STUDENT_PASSWORD))
    seed_schedule(session, groups, subjects, teachers)
    seed_grades(session, rng, groups, subjects, teachers)


def has_data(session: Session) -> bool:
    return session.scalar(select(func.count()).select_from(User)) > 0


def clear_all(session: Session) -> None:
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    session.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Fill the database with demo data.")
    parser.add_argument("--reset", action="store_true", help="delete all existing data first")
    args = parser.parse_args()

    with SessionLocal() as session:
        if has_data(session):
            if not args.reset:
                print("The database already has data. Run with --reset to recreate it.")
                return
            clear_all(session)
        seed(session)
        session.commit()

    print("Demo data created. Logins:")
    print(f"  admin:    {ADMIN_EMAIL} / {ADMIN_PASSWORD}")
    print(f"  teacher:  {TEACHERS[0][0]}@example.edu / {TEACHER_PASSWORD}")
    print(f"  students: <first>.<last>@student.example.edu / {STUDENT_PASSWORD}")


if __name__ == "__main__":
    main()
