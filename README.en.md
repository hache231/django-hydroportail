# HydroPortail

[Français](README.md) · **English**

[![CI](https://github.com/hache231/django-hydroportail/actions/workflows/ci.yml/badge.svg)](https://github.com/hache231/django-hydroportail/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
![Django 5.2 LTS](https://img.shields.io/badge/django-5.2%20LTS-0C4B33?logo=django&logoColor=white)
![PostGIS](https://img.shields.io/badge/PostGIS-3.5-336791?logo=postgresql&logoColor=white)
![Coverage](https://img.shields.io/badge/coverage-99%25-brightgreen)
[![MIT License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

A Django + GeoDjango + PostGIS **geoportal** that maps fuel stations, depots and retailers across
a country, with cascading filters by province, territory and sector. Originally built for the
Democratic Republic of the Congo, it ships with a fictional country for demonstration.

![HydroPortail interactive map](docs/capture-carte.jpg)

## Features

- Interactive Leaflet map: clustered markers, legend, administrative boundaries.
- Cascading filters province › territory › sector, search (name, address, operator), point types
  with live counts, status.
- Detailed card for each point: operator, address, opening hours, capacity, products, services.
- French user interface, keyboard-accessible and mobile-friendly (bottom drawer panel).
- User accounts (email login) with brute-force protection.
- Documented JSON / GeoJSON API (OpenAPI).

## About the project

The original version was built between **December 2024 and January 2025** (last commit of the
original version: January 13, 2025).

In December 2026 it was **re-audited with the help of AI** (security, database, architecture,
UX/UI, DevOps) to publish a cleaner, safer and more maintainable version.

## Demo data

The repository contains **no real-world data**. It ships with the **République démocratique de
Drissu**, an entirely fictional country (12 provinces, 50 territories, 172 sectors, 48 stations)
generated for demonstration and placed in empty South Atlantic ocean. See
[`data/demo/`](data/demo/README.md).

![Map of the fictional République démocratique de Drissu](docs/carte-drissu.svg)

## Stack

- Python 3.12, Django 5.2 LTS, GeoDjango
- PostgreSQL 17 + PostGIS 3.5
- django-ninja, django-axes, django-environ, WhiteNoise, Gunicorn
- Leaflet 1.9 and Leaflet.markercluster, self-hosted (no CDN)
- Docker Compose, uv, Ruff, mypy, pytest

## Quick start

Requirement: [Docker](https://docs.docker.com/get-docker/) with Docker Compose. Nothing else to
install: Django, GDAL and PostGIS run in containers.

```bash
git clone https://github.com/hache231/django-hydroportail.git
cd django-hydroportail
docker compose up -d
docker compose exec web python manage.py migrate
docker compose exec web python manage.py load_demo_data
docker compose exec web python manage.py createsuperuser
```

The app is served on <http://localhost:8000> (admin: `/admin/`). If port 8000 is taken, run
`WEB_PORT=8010 docker compose up -d`.

By default the map only shows the fictional country's boundaries, without any external base map.
For real-world data, set `MAP_TILE_URL` and `MAP_TILE_ATTRIBUTION` (see `.env.example`).

## API

Read-only JSON API ([django-ninja](https://django-ninja.dev/)) for authenticated users.
Interactive OpenAPI docs at `/api/docs` (staff only); the schema is committed in
[docs/openapi.json](docs/openapi.json).

| Method | Route | Description |
|---|---|---|
| GET | `/api/provinces` | Provinces (centroid, bounding box) |
| GET | `/api/territories?province=P03` | Territories, filterable by province |
| GET | `/api/sectors?territory=P03-T02` | Sectors, filterable by territory |
| GET | `/api/station-types` | Point types (station, depot, retailer) |
| GET | `/api/boundaries/{province\|territory\|sector}?parent=` | Simplified boundaries as GeoJSON |
| GET | `/api/stations` | Distribution points as GeoJSON |
| GET | `/api/stations/{code}` | Point details (products, services, suppliers) |

`/api/stations` filters: `province`, `territory`, `sector` (codes), `type` (id), `status`
(`operational`, `under_works`, `closed`), `q` (name, address or operator),
`bbox=min_lon,min_lat,max_lon,max_lat` and `limit` (max 5,000).

## Quality

```bash
docker compose exec web ruff check .            # lint
docker compose exec web ruff format --check .   # formatting
docker compose exec web mypy                    # type checking (django-stubs)
docker compose exec web pytest --cov            # tests + coverage (threshold: 95 %)
```

Tests run against a real PostGIS database, like production.

[pre-commit](https://pre-commit.com/) hooks check every commit (ruff, large files, private keys,
secrets with gitleaks). Enable them once after cloning:

```bash
uv run pre-commit install
```

## CI and deployment

Every push and pull request runs [GitHub Actions](.github/workflows/ci.yml):

| Job | Checks |
|---|---|
| Lint & secrets | pre-commit hooks (ruff, gitleaks on the full history, file checks) |
| Dependency audit | `pip-audit` on production dependencies |
| Types & tests | mypy, migrations up to date, pytest + coverage on PostGIS, strict `check --deploy` |
| Production image | builds the `prod` image and probes `/healthz/` |

[Dependabot](.github/dependabot.yml) proposes weekly updates (Python, actions, Docker).

A single-server production example (Caddy with automatic HTTPS, Gunicorn, PostGIS, backups) is
described in [docs/deploiement.md](docs/deploiement.md) (French).

## Project layout

```
config/          # settings (base, dev, test, prod), urls, wsgi/asgi
apps/
  core/          # shared pages, healthcheck
  accounts/      # authentication
  geoportal/     # geographic reference data, stations, map, API
templates/       # global templates
static/          # static sources (CSS, JS, self-hosted vendors)
data/demo/       # fictional dataset (GeoJSON)
scripts/         # tools (demo data generator)
deploy/          # production example (compose, Caddy)
docs/            # deployment guide, OpenAPI schema, images
tests/
```

## Contributing

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) (French) and the
[code of conduct](CODE_OF_CONDUCT.md). For security issues, follow [SECURITY.md](SECURITY.md).
Release history: [CHANGELOG.md](CHANGELOG.md).

## License

[MIT](LICENSE)
