FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Utilisateur non-root pour limiter la surface d'attaque
RUN groupadd --system app && useradd --system --gid app app \
    && mkdir -p /var/lib/aris-portal/uploads \
    && chown -R app:app /var/lib/aris-portal/uploads

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

COPY pyproject.toml ./
RUN uv sync --no-dev --no-install-project

COPY app ./app
COPY alembic.ini ./
COPY alembic ./alembic

USER app

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

