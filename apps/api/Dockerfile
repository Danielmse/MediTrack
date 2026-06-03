FROM python:3.12-slim

WORKDIR /app

RUN pip install uv --no-cache-dir

# Install dependencies from lockfile first (cached layer)
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --no-dev --locked

# Copy source and migration files
COPY src/ ./src/
COPY alembic.ini ./
COPY alembic/ ./alembic/

EXPOSE 8001

# Run migrations then start the production server
CMD ["sh", "-c", "uv run alembic upgrade head && uv run fastapi run src/mediatrack_api/main.py --host 0.0.0.0 --port 8001"]
