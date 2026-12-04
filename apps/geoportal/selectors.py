"""Requêtes de lecture du géoportail.

Les vues et l'API passent par ces fonctions : la logique de filtrage et les optimisations
(select_related, prefetch) sont écrites une seule fois.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from django.contrib.gis.geos import Polygon
from django.db.models import Q, QuerySet

from .models import Province, Sector, Station, StationType, Territory


@dataclass(frozen=True)
class StationFilters:
    province: str | None = None
    territory: str | None = None
    sector: str | None = None
    station_type: int | None = None
    status: str | None = None
    search: str | None = None
    bbox: tuple[float, float, float, float] | None = None


def list_provinces() -> QuerySet[Province]:
    return Province.objects.order_by("name")


def list_territories(province: str | None = None) -> QuerySet[Territory]:
    queryset = Territory.objects.select_related("province").order_by("name")
    if province:
        queryset = queryset.filter(province__code=province)
    return queryset


def list_sectors(territory: str | None = None) -> QuerySet[Sector]:
    queryset = Sector.objects.select_related("territory__province").order_by("name")
    if territory:
        queryset = queryset.filter(territory__code=territory)
    return queryset


def list_station_types() -> QuerySet[StationType]:
    return StationType.objects.order_by("name")


def list_stations(filters: StationFilters) -> QuerySet[Station]:
    queryset = Station.objects.select_related(
        "station_type", "operator", "sector__territory__province"
    ).order_by("name")

    if filters.sector:
        queryset = queryset.filter(sector__code=filters.sector)
    elif filters.territory:
        queryset = queryset.filter(sector__territory__code=filters.territory)
    elif filters.province:
        queryset = queryset.filter(sector__territory__province__code=filters.province)

    if filters.station_type:
        queryset = queryset.filter(station_type_id=filters.station_type)
    if filters.status:
        queryset = queryset.filter(status=filters.status)
    if filters.search:
        term = filters.search.strip()
        queryset = queryset.filter(
            Q(name__icontains=term) | Q(address__icontains=term) | Q(operator__name__icontains=term)
        )
    if filters.bbox:
        queryset = queryset.filter(location__within=Polygon.from_bbox(filters.bbox))
    return queryset


def get_station(code: str) -> Station:
    return (
        Station.objects.select_related("station_type", "operator", "sector__territory__province")
        .prefetch_related("products", "services", "suppliers")
        .get(code=code)
    )


AREA_MODELS: dict[str, type[Province] | type[Territory] | type[Sector]] = {
    "province": Province,
    "territory": Territory,
    "sector": Sector,
}
PARENT_FIELD = {"territory": "province__code", "sector": "territory__code"}


def list_boundaries(level: str, parent: str | None = None) -> QuerySet[Any]:
    model = AREA_MODELS[level]
    queryset = model.objects.only("code", "name", "boundary").order_by("name")
    if parent and level in PARENT_FIELD:
        queryset = queryset.filter(**{PARENT_FIELD[level]: parent})
    return queryset
