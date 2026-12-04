# Déploiement

Exemple de mise en production sur **un seul serveur** (VPS, instance cloud) avec Docker :

```
Internet ──443──▶ Caddy (HTTPS automatique, en-têtes de sécurité)
                    │
                    ▼
                  Django + Gunicorn (image `prod`, utilisateur non privilégié)
                    │
                    ▼
                  PostgreSQL 17 + PostGIS 3.5 (volume persistant)
```

## Prérequis

- Un serveur Linux avec Docker et Docker Compose.
- Un nom de domaine dont l'enregistrement DNS pointe vers le serveur (ports 80 et 443 ouverts) :
  Caddy obtient et renouvelle seul le certificat Let's Encrypt.

## Première installation

```bash
git clone https://github.com/hache231/django-hydroportail.git
cd django-hydroportail
cp deploy/.env.example deploy/.env    # puis remplir DOMAIN, DJANGO_SECRET_KEY, POSTGRES_PASSWORD
docker compose -f deploy/compose.prod.yaml --env-file deploy/.env up -d --build
docker compose -f deploy/compose.prod.yaml --env-file deploy/.env run --rm web python manage.py migrate
docker compose -f deploy/compose.prod.yaml --env-file deploy/.env run --rm web python manage.py createsuperuser
```

Pour une démonstration, charger le pays fictif :

```bash
docker compose -f deploy/compose.prod.yaml --env-file deploy/.env run --rm web python manage.py load_demo_data
```

## Mise à jour

```bash
git pull
docker compose -f deploy/compose.prod.yaml --env-file deploy/.env up -d --build
docker compose -f deploy/compose.prod.yaml --env-file deploy/.env run --rm web python manage.py migrate
```

## Sauvegardes

Sauvegarde quotidienne de la base (à planifier avec cron ou un timer systemd) :

```bash
docker compose -f deploy/compose.prod.yaml --env-file deploy/.env exec -T db \
  pg_dump -U hydro -Fc hydroportail > "sauvegarde-$(date +%F).dump"
```

Restauration :

```bash
docker compose -f deploy/compose.prod.yaml --env-file deploy/.env exec -T db \
  pg_restore -U hydro -d hydroportail --clean --if-exists < sauvegarde-AAAA-MM-JJ.dump
```

Conserver les sauvegardes hors du serveur (stockage objet) et tester régulièrement une restauration.

## Sécurité en place

| Mesure | Où |
|---|---|
| HTTPS forcé, HSTS, cookies `Secure` et `HttpOnly` | `config/settings/prod.py`, Caddy |
| Content-Security-Policy, `X-Content-Type-Options`, `Referrer-Policy` | `deploy/Caddyfile` |
| Secrets uniquement dans les variables d'environnement | `deploy/.env` (non versionné) |
| Verrouillage après 5 échecs de connexion (IP réelle derrière le proxy) | django-axes |
| Processus applicatif sans privilèges, `DEBUG=False` | `Dockerfile`, settings de production |
| Sonde de santé `/healthz/` | Docker healthcheck, supervision externe |

`python manage.py check --deploy --fail-level WARNING` est exécuté par la CI sur chaque commit.

## Journaux

Gunicorn et Django écrivent sur la sortie standard :

```bash
docker compose -f deploy/compose.prod.yaml --env-file deploy/.env logs -f web
```
