# Student Records System

Course work (variant 16): a web system for managing student records — groups, grades, academic debts, class schedule and reports.

## Features
- **Admin** (dean's office): manages groups, subjects, teachers and students; builds the schedule with conflict checks; opens gradebooks; changes settings; gets reports with charts and CSV export.
- **Teacher**: sees their schedule, enters grades and retakes.
- **Student**: sees their grades, average, academic debts and schedule.
- Averages and debts are recalculated automatically after every grade.

## Tech stack
- **Backend:** Python, FastAPI, SQLAlchemy 2, Alembic, JWT authentication
- **Frontend:** React, TypeScript, Vite, Mantine, TanStack Query
- **Database:** PostgreSQL 16

## Run with Docker
You need only [Docker](https://www.docker.com/products/docker-desktop/).

```powershell
git clone https://github.com/PythonWizardry/course-work.git
cd course-work
docker compose up -d --build
```

- Web UI: http://localhost:5173
- API documentation: http://localhost:8000/docs

The tables and demo data are created on the first start. `docker compose down` stops the app and keeps the data.

| Role | Email | Password |
|---|---|---|
| Admin | `admin@example.edu` | `admin123` |
| Teacher | `o.kovalenko@example.edu` | `teacher123` |
| Student | `maksym.boiko@student.example.edu` | `student123` |

## Run for development
You need Docker, [uv](https://docs.astral.sh/uv/) and Node.js 24. Ports 8000 and 5173 must be free (`docker compose down` first).

```powershell
docker compose up -d db                      # PostgreSQL on port 5433

cd backend
Copy-Item .env.example .env
uv run alembic upgrade head                  # create the tables
uv run python -m app.seed                    # demo data
uv run fastapi dev app/main.py

# in a second terminal
cd frontend
npm install
npm run dev
```

Tests: `uv run pytest` in `backend/`.

## Architecture
Layers: routers → services / facade → repositories → models.

| GoF pattern | Used for | Code |
|---|---|---|
| State | Life of a grade: not graded, passed, debt, commission | [`grade_states.py`](backend/app/domain/grade_states.py) |
| Strategy | Average grade formulas | [`average_strategies.py`](backend/app/domain/average_strategies.py) |
| Observer | Updating the average and debts after a grade | [`observers.py`](backend/app/domain/observers.py) |
| Facade | One entry point for gradebook operations | [`gradebook.py`](backend/app/facades/gradebook.py) |
| Template Method | Common steps of every report | [`reports/base.py`](backend/app/reports/base.py) |
| Factory Method | Creating a report by its type | [`reports/factory.py`](backend/app/reports/factory.py) |

Use case, class and database diagrams are in [`UML_diagrams/`](UML_diagrams/).
