"""Texts shown on the API documentation page (/docs)."""

API_DESCRIPTION = """
Student records of a university: groups, students, teachers, subjects, grades,
academic debts, class schedule and reports.

**Authorization:** log in with `POST /api/v1/auth/login` (or the *Authorize* button),
then send `Authorization: Bearer <token>`. What you may do depends on your role.

**Errors** are always JSON with a `detail` text:

* `401` not logged in, `403` not allowed for you
* `404` no such record, `409` conflicts with existing data
* `422` invalid request; `errors` lists the bad fields
* `500` unexpected server error
"""

# The order here is the order of the sections on the page.
TAGS = [
    {"name": "auth", "description": "Log in and see who you are."},
    {"name": "groups", "description": "Academic groups and their gradebooks."},
    {"name": "subjects", "description": "Subjects and their ECTS credits."},
    {"name": "teachers", "description": "Teachers and their accounts (admin only)."},
    {
        "name": "teacher: my profile",
        "description": "My record and the grade rows I may record (teachers).",
    },
    {"name": "students", "description": "Students and their accounts (admin only)."},
    {"name": "student: my records", "description": "My profile, grades and debts (students)."},
    {"name": "gradebooks", "description": "Open a grade sheet (admin)."},
    {"name": "grades", "description": "Record a score or a retake (the assigned teacher)."},
    {"name": "schedule", "description": "Weekly classes; managing slots is admin only."},
    {"name": "settings", "description": "Pass threshold and average formula (admin only)."},
    {"name": "reports", "description": "Reports as JSON or CSV (admin only)."},
    {"name": "health", "description": "Is the API up and the database reachable."},
]
