# Journal des modifications

Format inspiré de [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/), versions suivant
[Semantic Versioning](https://semver.org/lang/fr/).

## [Non publié]

### Modifié

- Passage de Django 5.2 LTS à Django 6.1 (contrainte `>=6.1,<6.2`), validé par la CI.
- Actions GitHub mises à jour : `actions/checkout` v7, `astral-sh/setup-uv` v7.
- Dependabot ne propose plus que des correctifs de Python pour l'image Docker (3.12.x).

## [1.0.0] - 2026-12-04

Refonte complète de la version d'origine, à la suite d'un audit assisté par l'IA (sécurité, base
de données, architecture, UX/UI, DevOps). Nouveau dépôt, nouvel historique : aucun fichier de la
version d'origine n'est repris tel quel.

### Ajouté

- Carte Leaflet interactive : filtres en cascade province › territoire › secteur, recherche,
  filtres par type et statut avec compteurs, regroupement des marqueurs, légende, contours des
  zones, fiche station accessible, tiroir sur mobile.
- API JSON / GeoJSON en lecture seule (django-ninja) avec schéma OpenAPI versionné.
- Pays fictif de démonstration (République démocratique de Drissu), généré de façon
  déterministe, et commande idempotente `load_demo_data`.
- Comptes utilisateurs par adresse email, inscription validée, verrouillage après 5 échecs de
  connexion (django-axes), déconnexion en POST.
- Environnement Docker (PostGIS 17 + GDAL 3.10), exemple de production avec Caddy et HTTPS.
- Qualité : 79 tests sur PostGIS, 99 % de couverture, mypy, ruff, hooks pre-commit avec gitleaks.
- CI GitHub Actions (lint, secrets, audit des dépendances, tests, image de production),
  Dependabot.
- Documentation : README français et anglais, guide de déploiement, CONTRIBUTING, SECURITY,
  code de conduite, AGENTS.md, llms.txt.

### Modifié (par rapport à la version d'origine)

- SQLite remplacé par PostgreSQL + PostGIS ; coordonnées stockées en géométries (SRID 4326).
- Modèle de données normalisé : une station n'est rattachée qu'à son secteur ; suppressions en
  `PROTECT` au lieu de `CASCADE` ; contraintes d'unicité.
- Inscription réduite au nom, au prénom et à l'email (minimisation des données personnelles).
- Settings découpés par environnement, secrets lus dans les variables d'environnement.
- Bibliothèques front-end auto-hébergées au lieu de CDN.

### Sécurité

- Correction d'une XSS stockée dans la carte (données injectées en HTML).
- Suppression de la clé secrète, de la base de données et des fichiers de build versionnés.
- Endpoint public non authentifié supprimé ; erreurs 500 sur entrées invalides corrigées.
- `DEBUG` désactivé en production, HTTPS, HSTS, CSP et cookies sécurisés.

## Version d'origine (12 décembre 2024 – 13 janvier 2025)

Première version du géoportail, développée pour la République démocratique du Congo. Non
publiée ; conservée en archive privée.
