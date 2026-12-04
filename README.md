# HydroPortail

Géoportail de visualisation des stations-service, dépôts et points de vente d'hydrocarbures en
République démocratique du Congo, avec filtrage par province, territoire et secteur.

> 🚧 Refonte en cours : la structure du projet est en place, les fonctionnalités sont réintégrées
> progressivement.

## À propos du projet

Ce projet a été développé initialement entre **décembre 2024 et janvier 2025** (dernier commit de
la version d'origine : 13 janvier 2025).

En décembre 2026, il a été **ré-audité avec l'aide de l'IA** (sécurité, base de données,
architecture, UX/UI, DevOps) afin d'en publier une version plus propre, sécurisée et maintenable.

## Stack

- Python 3.12, Django 5.2 LTS
- PostgreSQL (SQLite en développement local)
- django-environ, WhiteNoise, Gunicorn
- uv, Ruff, pytest

## Démarrage rapide

Prérequis : [uv](https://docs.astral.sh/uv/).

```bash
git clone <url-du-depot> hydroportail
cd hydroportail
cp .env.example .env
uv sync
uv run python manage.py migrate
uv run python manage.py runserver
```

## Qualité

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

## Structure

```
config/          # settings (base, dev, test, prod), urls, wsgi/asgi
apps/
  core/          # pages transverses, healthcheck
  accounts/      # authentification et profils
  geoportal/     # référentiel géographique, stations, carte
templates/       # gabarits globaux
static/          # ressources statiques sources
tests/
```

## Licence

MIT
