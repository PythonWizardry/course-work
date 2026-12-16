FROM python:3.14-slim
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /usr/local/bin/uv
WORKDIR /app

# Dependencies first: this layer is rebuilt only when they change, not on every code change.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev
ENV PATH="/app/.venv/bin:$PATH"

COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app

EXPOSE 8000
# Create or update the tables, add the demo data (only to an empty database), then start the API.
CMD ["sh", "-c", "alembic upgrade head && python -m app.seed && exec fastapi run app/main.py --port 8000"]
