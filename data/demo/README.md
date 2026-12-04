# Données de démonstration : République démocratique de Drissu

![Carte de la République démocratique de Drissu](../../docs/carte-drissu.svg)

La **République démocratique de Drissu** est un **pays entièrement fictif**, créé pour que HydroPortail
puisse être installé, testé et montré sans utiliser aucune donnée réelle.

- La silhouette s'inspire librement de la RDC (couloir vers l'océan, appendice au sud-est) et de
  la France (corps hexagonal), sans reprendre aucune frontière réelle.
- Les noms (pays, capitale Bala-Ville, provinces, territoires, secteurs, entreprises,
  stations, adresses) sont inventés. Toute ressemblance avec un lieu ou une entreprise existante
  serait fortuite.
- Le pays est placé dans une zone d'océan vide de l'Atlantique Sud (longitudes −22,6° à −8,7°,
  latitudes −30,7° à −18,1°). Les coordonnées sont de vraies coordonnées WGS 84 (EPSG:4326),
  utilisables telles quelles avec PostGIS et Leaflet, mais elles ne recouvrent aucune terre
  émergée.

## Contenu

| Fichier | Contenu | Nombre |
|---|---|---|
| `country.geojson` | Contour du pays, capitale | 1 |
| `provinces.geojson` | Provinces | 12 |
| `territories.geojson` | Territoires (rattachés à une province) | 50 |
| `sectors.geojson` | Secteurs (rattachés à un territoire) | 172 |
| `stations.geojson` | Stations-service, dépôts et détaillants | 48 |

Chaque entité administrative est un `Feature` dont la géométrie est un `MultiPolygon` et dont
les propriétés sont :

| Propriété | Description |
|---|---|
| `code` | Identifiant hiérarchique : `P03`, `P03-T02`, `P03-T02-S01` |
| `name` | Nom |
| `parent_code` | Code de l'entité parente (`null` pour les provinces) |
| `centroid` | `[longitude, latitude]` d'un point situé à l'intérieur de l'entité |

Chaque station est un `Feature` de type `Point` avec les propriétés `code`, `name`, `type`,
`operator`, `address`, `sector_code`, `status`, `storage_capacity_m3`, `opening_time`,
`closing_time`, `products`, `services` et `sources`.

Les découpages sont emboîtés et sans chevauchement : chaque secteur est inclus dans son
territoire, chaque territoire dans sa province, et les provinces couvrent tout le pays.

## Régénérer

Les fichiers sont produits par un script déterministe (graine fixe) : le relancer redonne
exactement les mêmes fichiers.

```bash
uv run --group data python scripts/generate_demo_country.py
```

## Licence

Ces données fictives sont placées dans le domaine public
([CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/deed.fr)).
