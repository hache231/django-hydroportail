"""API JSON du géoportail (lecture seule, réservée aux utilisateurs connectés).

Les entités sont exposées par leur `code` (identifiant stable) et jamais par leur clé primaire.
La documentation OpenAPI est servie sur /api/docs pour les membres du staff.
"""

from __future__ import annotations

import json
from typing import Literal

from django.contrib.admin.views.decorators import staff_member_required
from ninja import NinjaAPI, Query, Router, Status
from ninja.errors import HttpError
from ninja.security import django_auth

from . import selectors
from .models import Station
from .schemas import (
    AreaOut,
    BoundaryCollection,
    ErrorOut,
    StationCollection,
    StationDetailFeature,
    StationTypeOut,
)

MAX_STATIONS = 5000
# Tolérance de simplification des limites (degrés) : suffisante pour l'affichage.
SIMPLIFY_TOLERANCE = {"province": 0.01, "territory": 0.005, "sector": 0.002}

api = NinjaAPI(
    title="HydroPortail API",
    version="1.0",
    description="Référentiel géographique et points de distribution d'hydrocarbures.",
    auth=django_auth,
    urls_namespace="api",
    docs_decorator=staff_member_required,
)
router = Router(tags=["Géoportail"])


# --- Sérialisation ----------------------------------------------------------------------------


def _area(area, parent_code: str | None = None) -> dict:
    return {
        "code": area.code,
        "name": area.name,
        "parent_code": parent_code,
        "centroid": (area.centroid.x, area.centroid.y),
        "bbox": area.boundary.extent,
    }


def _ref(area) -> dict:
    return {"code": area.code, "name": area.name}


def _station(station: Station) -> dict:
    sector = station.sector
    return {
        "id": station.code,
        "geometry": {"coordinates": (station.location.x, station.location.y)},
        "properties": {
            "code": station.code,
            "name": station.name,
            "type": station.station_type.name,
            "type_id": station.station_type_id,
            "operator": station.operator.name,
            "address": station.address,
            "status": station.status,
            "status_label": station.get_status_display(),
            "storage_capacity_m3": station.storage_capacity_m3,
            "opening_time": station.opening_time,
            "closing_time": station.closing_time,
            "sector": _ref(sector),
            "territory": _ref(sector.territory),
            "province": _ref(sector.territory.province),
        },
    }


def _parse_bbox(raw: str | None) -> tuple[float, float, float, float] | None:
    if not raw:
        return None
    try:
        min_x, min_y, max_x, max_y = (float(part) for part in raw.split(","))
    except ValueError as exc:
        raise HttpError(422, "bbox attend 4 nombres : min_lon,min_lat,max_lon,max_lat") from exc
    if not (-180 <= min_x < max_x <= 180 and -90 <= min_y < max_y <= 90):
        raise HttpError(422, "bbox hors limites ou mal ordonnée.")
    return min_x, min_y, max_x, max_y


# --- Référentiel ------------------------------------------------------------------------------


@router.get("/provinces", response=list[AreaOut], summary="Lister les provinces")
def provinces(request):
    return [_area(p) for p in selectors.list_provinces()]


@router.get("/territories", response=list[AreaOut], summary="Lister les territoires")
def territories(request, province: str | None = None):
    return [_area(t, t.province.code) for t in selectors.list_territories(province)]


@router.get("/sectors", response=list[AreaOut], summary="Lister les secteurs")
def sectors(request, territory: str | None = None):
    return [_area(s, s.territory.code) for s in selectors.list_sectors(territory)]


@router.get("/station-types", response=list[StationTypeOut], summary="Lister les types de point")
def station_types(request):
    return list(selectors.list_station_types())


@router.get(
    "/boundaries/{level}",
    response=BoundaryCollection,
    summary="Limites administratives (GeoJSON simplifié)",
)
def boundaries(
    request,
    level: Literal["province", "territory", "sector"],
    parent: str | None = None,
):
    tolerance = SIMPLIFY_TOLERANCE[level]
    features = [
        {
            "id": area.code,
            "geometry": json.loads(area.boundary.simplify(tolerance, preserve_topology=True).json),
            "properties": _ref(area),
        }
        for area in selectors.list_boundaries(level, parent)
    ]
    return {"features": features}


# --- Points de distribution -------------------------------------------------------------------


@router.get("/stations", response=StationCollection, summary="Rechercher des points (GeoJSON)")
def stations(
    request,
    province: str | None = None,
    territory: str | None = None,
    sector: str | None = None,
    type: int | None = Query(None, description="Identifiant du type de point"),  # noqa: A002
    status: Literal["operational", "under_works", "closed"] | None = None,
    q: str | None = Query(None, max_length=100, description="Recherche nom, adresse, exploitant"),
    bbox: str | None = Query(None, description="min_lon,min_lat,max_lon,max_lat"),
    limit: int = Query(MAX_STATIONS, ge=1, le=MAX_STATIONS),
):
    filters = selectors.StationFilters(
        province=province,
        territory=territory,
        sector=sector,
        station_type=type,
        status=status,
        search=q,
        bbox=_parse_bbox(bbox),
    )
    queryset = selectors.list_stations(filters)
    rows = list(queryset[: limit + 1])
    return {
        "count": min(len(rows), limit),
        "truncated": len(rows) > limit,
        "features": [_station(s) for s in rows[:limit]],
    }


@router.get(
    "/stations/{code}",
    response={200: StationDetailFeature, 404: ErrorOut},
    summary="Détail d'un point",
)
def station_detail(request, code: str):
    try:
        station = selectors.get_station(code)
    except Station.DoesNotExist:
        return Status(404, {"detail": "Point introuvable."})
    data = _station(station)
    data["properties"] |= {
        "products": [p.name for p in station.products.all()],
        "services": [s.name for s in station.services.all()],
        "suppliers": [s.name for s in station.suppliers.all()],
    }
    return data


api.add_router("/", router)
