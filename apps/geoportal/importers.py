"""Import du jeu de données GeoJSON (format de `data/demo/`).

L'import est idempotent : chaque entité est identifiée par son `code` et mise à jour si elle
existe déjà. Tout se fait dans une transaction : en cas d'erreur, rien n'est écrit.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import time
from pathlib import Path

from django.contrib.gis.geos import GEOSGeometry, MultiPolygon, Point
from django.db import transaction

from .models import (
    SRID,
    Operator,
    Product,
    Province,
    Sector,
    Service,
    Station,
    StationType,
    Supplier,
    Territory,
)

STATUS_BY_LABEL = {label: value for value, label in Station.Status.choices}


@dataclass(frozen=True)
class ImportReport:
    provinces: int
    territories: int
    sectors: int
    stations: int


def _features(directory: Path, name: str) -> list[dict]:
    with (directory / f"{name}.geojson").open(encoding="utf-8") as fh:
        return json.load(fh)["features"]


def _boundary(feature: dict) -> MultiPolygon:
    geom = GEOSGeometry(json.dumps(feature["geometry"]), srid=SRID)
    return geom if isinstance(geom, MultiPolygon) else MultiPolygon(geom, srid=SRID)


def _area_fields(feature: dict) -> dict:
    props = feature["properties"]
    lon, lat = props["centroid"]
    return {
        "name": props["name"],
        "boundary": _boundary(feature),
        "centroid": Point(lon, lat, srid=SRID),
    }


def _time(value: str | None) -> time | None:
    return time.fromisoformat(value) if value else None


def _references(model, names: list[str]) -> list:
    return [model.objects.get_or_create(name=name)[0] for name in names]


@transaction.atomic
def import_dataset(directory: Path) -> ImportReport:
    provinces = {}
    for feature in _features(directory, "provinces"):
        code = feature["properties"]["code"]
        provinces[code], _ = Province.objects.update_or_create(
            code=code, defaults=_area_fields(feature)
        )

    territories = {}
    for feature in _features(directory, "territories"):
        props = feature["properties"]
        territories[props["code"]], _ = Territory.objects.update_or_create(
            code=props["code"],
            defaults={**_area_fields(feature), "province": provinces[props["parent_code"]]},
        )

    sectors = {}
    for feature in _features(directory, "sectors"):
        props = feature["properties"]
        sectors[props["code"]], _ = Sector.objects.update_or_create(
            code=props["code"],
            defaults={**_area_fields(feature), "territory": territories[props["parent_code"]]},
        )

    stations = _features(directory, "stations")
    for feature in stations:
        props = feature["properties"]
        lon, lat = feature["geometry"]["coordinates"]
        station, _ = Station.objects.update_or_create(
            code=props["code"],
            defaults={
                "name": props["name"],
                "station_type": StationType.objects.get_or_create(name=props["type"])[0],
                "operator": Operator.objects.get_or_create(name=props["operator"])[0],
                "sector": sectors[props["sector_code"]],
                "address": props["address"],
                "location": Point(lon, lat, srid=SRID),
                "status": STATUS_BY_LABEL[props["status"]],
                "storage_capacity_m3": props.get("storage_capacity_m3"),
                "opening_time": _time(props.get("opening_time")),
                "closing_time": _time(props.get("closing_time")),
            },
        )
        station.products.set(_references(Product, props.get("products", [])))
        station.services.set(_references(Service, props.get("services", [])))
        station.suppliers.set(_references(Supplier, props.get("sources", [])))

    return ImportReport(
        provinces=len(provinces),
        territories=len(territories),
        sectors=len(sectors),
        stations=len(stations),
    )
