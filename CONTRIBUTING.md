# Contribuer à HydroPortail

Merci de votre intérêt ! Les contributions sont les bienvenues : signalement de bug, idée,
documentation ou code.

## Avant de commencer

- Pour un bug ou une idée, ouvrez d'abord une [issue](https://github.com/hache231/django-hydroportail/issues)
  avec le modèle adapté.
- Pour une faille de sécurité, **n'ouvrez pas d'issue publique** : suivez [SECURITY.md](SECURITY.md).
- En participant, vous acceptez le [code de conduite](CODE_OF_CONDUCT.md).

## Environnement de développement

Prérequis : Docker (avec Docker Compose) et [uv](https://docs.astral.sh/uv/) pour les hooks.

```bash
git clone https://github.com/hache231/django-hydroportail.git
cd django-hydroportail
docker compose up -d
docker compose exec web python manage.py migrate
docker compose exec web python manage.py load_demo_data
uv run pre-commit install
```

## Vérifications avant une pull request

```bash
docker compose exec web ruff check .
docker compose exec web ruff format --check .
docker compose exec web mypy
docker compose exec web pytest --cov
```

La CI exécute les mêmes contrôles et refuse une couverture inférieure à 95 %. Si vous modifiez
l'API, régénérez le schéma OpenAPI :

```bash
docker compose exec web python manage.py export_openapi_schema \
  --api apps.geoportal.api.api --indent 2 --output docs/openapi.json
```

## Conventions

- **Code** : anglais (noms, commentaires techniques courts) ; **interface et documentation** :
  français. Les libellés des modèles passent par `verbose_name`.
- **Architecture** : la logique de lecture vit dans `selectors.py`, l'import dans
  `importers.py` ; les vues et l'API restent fines.
- **Sécurité** : aucune donnée n'est injectée en HTML côté JavaScript (`textContent` uniquement),
  aucun secret dans le code, aucune donnée réelle dans le dépôt.
- **Tests** : chaque correction de bug s'accompagne d'un test qui échouait avant.

## Messages de commit

Le projet suit [Conventional Commits](https://www.conventionalcommits.org/fr/) :

```
<type>(<portée optionnelle>): <description à l'impératif>
```

Types utilisés : `feat`, `fix`, `refactor`, `perf`, `test`, `docs`, `style`, `build`, `ci`,
`chore`. Exemples :

```
feat(map): add search by operator
fix(api): return 404 for unknown station code
docs: explain backup restoration
```

## Pull requests

1. Créez une branche depuis `main` (`feat/recherche-exploitant`, `fix/bbox-invalide`…).
2. Gardez la PR centrée sur un seul sujet, avec des commits lisibles.
3. Remplissez le modèle de PR : contexte, changements, captures si l'interface change.
4. Attendez une CI verte avant de demander une relecture.
