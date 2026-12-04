# HydroPortail

Géoportail de visualisation des stations-service, dépôts et points de vente d'hydrocarbures à
l'échelle d'un pays, avec filtrage par province, territoire et secteur. Conçu à l'origine pour la
RDC, il est livré avec un pays fictif pour la démonstration.

> 🚧 Refonte en cours : la structure du projet est en place, les fonctionnalités sont réintégrées
> progressivement.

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
- Docker Compose, uv, Ruff, pytest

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

## Qualité

```bash
docker compose exec web ruff check .
docker compose exec web ruff format --check .
docker compose exec web pytest
```

Les tests tournent sur une vraie base PostGIS, comme en production.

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
docs/            # illustrations
tests/
```

## Licence

MIT
