# HydroPortail

**Français** · [English](README.en.md)

[![CI](https://github.com/hache231/django-hydroportail/actions/workflows/ci.yml/badge.svg)](https://github.com/hache231/django-hydroportail/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
![Django 5.2 LTS](https://img.shields.io/badge/django-5.2%20LTS-0C4B33?logo=django&logoColor=white)
![PostGIS](https://img.shields.io/badge/PostGIS-3.5-336791?logo=postgresql&logoColor=white)
![Couverture](https://img.shields.io/badge/couverture-99%25-brightgreen)
[![Licence MIT](https://img.shields.io/badge/licence-MIT-blue)](LICENSE)

Géoportail de visualisation des stations-service, dépôts et points de vente d'hydrocarbures à
l'échelle d'un pays, avec filtrage par province, territoire et secteur. Conçu à l'origine pour la
RDC, il est livré avec un pays fictif pour la démonstration.

![Carte interactive HydroPortail](docs/capture-carte.jpg)

## Fonctionnalités

- Carte interactive (Leaflet) : marqueurs regroupés, légende, contours des zones.
- Filtres en cascade province › territoire › secteur, recherche (nom, adresse, exploitant), types de
  point avec compteurs, statut.
- Fiche détaillée de chaque point : exploitant, adresse, horaires, capacité, produits, services.
- Interface en français, utilisable au clavier et sur mobile (panneau en tiroir).
- Comptes utilisateurs (connexion par email), protection contre le brute force.
- API JSON / GeoJSON documentée (OpenAPI).

## À propos du projet

Ce projet a été développé initialement entre **décembre 2024 et janvier 2025** (dernier commit de
la version d'origine : 13 janvier 2025).

En décembre 2026, il a été **ré-audité avec l'aide de l'IA** (sécurité, base de données,
architecture, UX/UI, DevOps) afin d'en publier une version plus propre, sécurisée et maintenable.

## Données de démonstration

Le dépôt ne contient **aucune donnée réelle**. Il est livré avec la **République démocratique de Drissu**,
un pays fictif (12 provinces, 50 territoires, 172 secteurs, 48 stations) généré pour la
démonstration. Voir [`data/demo/`](data/demo/README.md).

![Carte de la République démocratique de Drissu](docs/carte-drissu.svg)

## Stack

- Python 3.12, Django 5.2 LTS, GeoDjango
- PostgreSQL 17 + PostGIS 3.5
- django-environ, WhiteNoise, Gunicorn
- Leaflet 1.9 et Leaflet.markercluster, auto-hébergés (aucun CDN)
- Docker Compose, uv, Ruff, mypy, pytest

## Démarrage rapide

Prérequis : [Docker](https://docs.docker.com/get-docker/) avec Docker Compose. Rien d'autre à
installer : Django, GDAL et PostGIS tournent dans des conteneurs.

```bash
git clone https://github.com/hache231/django-hydroportail.git
cd django-hydroportail
docker compose up -d
docker compose exec web python manage.py migrate
docker compose exec web python manage.py load_demo_data
docker compose exec web python manage.py createsuperuser
```

L'application est servie sur <http://localhost:8000> (administration : `/admin/`). Si le port
8000 est déjà pris, lancer `WEB_PORT=8010 docker compose up -d`.

Par défaut, la carte n'affiche que les limites du pays fictif, sans fond de carte externe. Pour
des données réelles, définir `MAP_TILE_URL` et `MAP_TILE_ATTRIBUTION` (voir `.env.example`).

## API

API JSON en lecture seule ([django-ninja](https://django-ninja.dev/)), réservée aux utilisateurs
connectés. Documentation OpenAPI interactive sur `/api/docs` (membres du staff) ; schéma
versionné dans [docs/openapi.json](docs/openapi.json).

| Méthode | Route | Description |
|---|---|---|
| GET | `/api/provinces` | Provinces (point central, emprise) |
| GET | `/api/territories?province=P03` | Territoires, filtrables par province |
| GET | `/api/sectors?territory=P03-T02` | Secteurs, filtrables par territoire |
| GET | `/api/station-types` | Types de point (station-service, dépôt, détaillant) |
| GET | `/api/boundaries/{province\|territory\|sector}?parent=` | Limites simplifiées en GeoJSON |
| GET | `/api/stations` | Points de distribution en GeoJSON |
| GET | `/api/stations/{code}` | Détail d'un point (produits, services, sources) |

Filtres de `/api/stations` : `province`, `territory`, `sector` (codes), `type` (identifiant),
`status` (`operational`, `under_works`, `closed`), `q` (nom, adresse ou exploitant),
`bbox=min_lon,min_lat,max_lon,max_lat` et `limit` (5 000 au maximum).

## Qualité

```bash
docker compose exec web ruff check .            # lint
docker compose exec web ruff format --check .   # formatage
docker compose exec web mypy                    # typage (django-stubs)
docker compose exec web pytest --cov            # tests + couverture (seuil : 95 %)
```

Les tests tournent sur une vraie base PostGIS, comme en production.

Des hooks [pre-commit](https://pre-commit.com/) vérifient chaque commit (ruff, fichiers volumineux,
clés privées, secrets avec gitleaks). À activer une fois après le clonage :

```bash
uv run pre-commit install
```

## Intégration continue et déploiement

Chaque push et chaque pull request déclenchent [GitHub Actions](.github/workflows/ci.yml) :

| Job | Contrôles |
|---|---|
| Lint et secrets | hooks pre-commit (ruff, gitleaks sur tout l'historique, fichiers) |
| Audit des dépendances | `pip-audit` sur les dépendances de production |
| Typage et tests | mypy, migrations à jour, pytest + couverture sur PostGIS, `check --deploy` strict |
| Image de production | construction de l'image `prod` et sonde `/healthz/` |

[Dependabot](.github/dependabot.yml) propose chaque semaine les mises à jour (Python, actions, Docker).

Un exemple de mise en production sur un serveur unique (Caddy avec HTTPS automatique, Gunicorn,
PostGIS, sauvegardes) est décrit dans [docs/deploiement.md](docs/deploiement.md).

## Structure

```
config/          # settings (base, dev, test, prod), urls, wsgi/asgi
apps/
  core/          # pages transverses, healthcheck
  accounts/      # authentification et profils
  geoportal/     # référentiel géographique, stations, carte
templates/       # gabarits globaux
static/          # ressources statiques sources
data/demo/       # jeu de données fictif (GeoJSON)
scripts/         # outils (génération des données de démonstration)
deploy/          # exemple de production (compose, Caddy)
docs/            # déploiement, illustrations et captures
tests/
```

## Contribuer

Les contributions sont les bienvenues : voir [CONTRIBUTING.md](CONTRIBUTING.md) et le
[code de conduite](CODE_OF_CONDUCT.md). Pour une faille de sécurité, suivre [SECURITY.md](SECURITY.md).
Historique des versions : [CHANGELOG.md](CHANGELOG.md).

## Licence

[MIT](LICENSE)
