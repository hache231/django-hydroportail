# Politique de sécurité

## Versions maintenues

| Version | Maintenue |
|---|---|
| 1.x (branche `main`) | ✅ |
| Version d'origine (2024–2025, non publiée) | ❌ |

## Signaler une vulnérabilité

**N'ouvrez pas d'issue publique.** Utilisez le signalement privé de GitHub :
onglet **Security** du dépôt → **Report a vulnerability**
([lien direct](https://github.com/hache231/django-hydroportail/security/advisories/new)).

Merci d'indiquer :

- la nature de la faille et son impact potentiel ;
- les étapes pour la reproduire (requêtes, captures, preuve de concept) ;
- la version ou le commit concerné.

Vous recevrez un accusé de réception sous 7 jours. Une fois le correctif publié, la faille est
documentée dans un avis de sécurité GitHub, avec mention de votre contribution si vous le
souhaitez.

## Mesures en place

Voir la section « Sécurité en place » de [docs/deploiement.md](docs/deploiement.md) :
HTTPS et HSTS, CSP, verrouillage après échecs de connexion, secrets hors du code, analyse des
secrets (gitleaks) et audit des dépendances (`pip-audit`) en CI, mises à jour Dependabot.
