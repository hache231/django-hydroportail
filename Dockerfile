# syntax=docker/dockerfile:1

# Image unique pour le développement et la production : Python 3.12 + bibliothèques
# géospatiales (GDAL, GEOS, PROJ) requises par GeoDjango.
FROM python:3.15-slim-trixie AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

RUN apt-get update \
    && apt-get install -y --no-install-recommends gdal-bin \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.13.8 /uv /usr/local/bin/uv

WORKDIR /app

# --- Développement : dépendances de dev, code monté en volume ---------------------------------
FROM base AS dev

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --group dev --no-install-project

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

# --- Production : dépendances minimales, utilisateur non privilégié --------------------------
FROM base AS prod

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY . .

RUN DJANGO_SETTINGS_MODULE=config.settings.prod \
    DJANGO_SECRET_KEY=collectstatic-only \
    DJANGO_ALLOWED_HOSTS=localhost \
    DJANGO_CSRF_TRUSTED_ORIGINS=https://localhost \
    DATABASE_URL=postgis://build:build@localhost:5432/build \
    python manage.py collectstatic --noinput

RUN useradd --system --uid 1000 --home-dir /app django && chown -R django /app
USER django

EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--access-logfile", "-"]
