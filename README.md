# Student Records System

Course work (variant 16): a web system for managing student records — groups, grades, academic debts, class schedule and reports.

## Features
- Roles: **Admin** (dean's office), **Teacher**, **Student** with JWT authentication.
- Teachers record credit and exam grades (including retakes); averages and academic debts are recalculated automatically.
- Students view their grades, average and debts.
- Admin manages groups, students, teachers and subjects, builds the schedule (with conflict checks), configures system settings and gets reports.

## Tech stack
FastAPI · SQLAlchemy 2 · Alembic · PostgreSQL · React (Vite + TypeScript)

## Architecture
Layered: routers → services → repositories → models.
Design patterns (GoF): Facade, Observer, Strategy, State, Factory Method, Template Method.

## Diagrams
UML use case, class diagram and ER database diagram (`*.drawio`, with PNG exports) are in [`UML_diagrams/`](UML_diagrams/).

## Setup
_To be added once the implementation starts._
