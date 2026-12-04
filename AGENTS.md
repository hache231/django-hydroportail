# AGENTS.md

Guide for AI coding agents (and humans) working on this repository.

## Project

HydroPortail: a Django 5.2 + GeoDjango/PostGIS geoportal that maps fuel stations, depots and
retailers, filterable by province › territory › sector. Ships with a **fictional** demo country
(République démocratique de Drissu) — the repository must never contain real data.

## Run everything through Docker

GDAL/GEOS/PROJ are only available inside the container. Do not run Django on the host.

```bash
docker compose up -d                                       # PostGIS + Django dev server
docker compose exec web python manage.py migrate
docker compose exec web python manage.py load_demo_data    # idempotent
```

## Checks (all must pass before committing)

```bash
docker compose exec web ruff check .
docker compose exec web ruff format --check .
docker compose exec web mypy
docker compose exec web pytest --cov        # coverage threshold: 95 %
```

Tests run against a real PostGIS database. If the API changes, regenerate the committed schema
(a test fails otherwise):

```bash
docker compose exec web python manage.py export_openapi_schema \
  --api apps.geoportal.api.api --indent 2 --output docs/openapi.json
```

## Layout

| Path | Role |
|---|---|
| `config/settings/{base,dev,test,prod}.py` | Settings; secrets only from environment variables |
| `apps/accounts/` | Email-based custom `User`, signup/login/logout, django-axes throttling |
| `apps/geoportal/models.py` | `Province` › `Territory` › `Sector` (MultiPolygon, SRID 4326), `Station` (Point) |
| `apps/geoportal/selectors.py` | All read queries (filtering, `select_related`) — reuse, don't duplicate |
| `apps/geoportal/api.py`, `schemas.py` | django-ninja read-only API, GeoJSON output, session auth |
| `apps/geoportal/importers.py` | Idempotent GeoJSON import used by `load_demo_data` |
| `templates/`, `static/css/`, `static/js/map.js` | Server-rendered pages, Leaflet map (vanilla JS module) |
| `static/vendor/` | Self-hosted Leaflet + markercluster — never edit, never replace with a CDN |
| `data/demo/`, `scripts/generate_demo_country.py` | Fictional dataset and its deterministic generator |
| `deploy/` | Production example (Caddy + Gunicorn + PostGIS) |

## Conventions

- Code identifiers in English; UI text, docs and `verbose_name` labels in French.
- Foreign keys to reference data use `on_delete=PROTECT`.
- Entities are exposed by their stable `code`, never by primary key.
- In JavaScript, never inject data as HTML: build DOM nodes and use `textContent`.
- Every bug fix comes with a test that failed before the fix.
- Commit messages follow Conventional Commits (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`,
  `build:`, `ci:`, `chore:`). No AI co-author trailers.

## Do not

- Commit secrets, `.env` files, database dumps or real-world station data.
- Weaken security settings in `config/settings/prod.py` or `deploy/Caddyfile`.
- Lower the coverage threshold or skip tests to make CI pass.
