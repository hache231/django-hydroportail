"""Schémas de réponse de l'API (GeoJSON pour tout ce qui s'affiche sur la carte)."""

from __future__ import annotations

from datetime import time
from typing import Any, Literal

from ninja import Schema

Coordinates = tuple[float, float]
BBox = tuple[float, float, float, float]


class AreaOut(Schema):
    code: str
    name: str
    parent_code: str | None = None
    centroid: Coordinates
    bbox: BBox


class StationTypeOut(Schema):
    id: int
    name: str


class AreaRef(Schema):
    code: str
    name: str


class StationProperties(Schema):
    code: str
    name: str
    type: str
    type_id: int
    operator: str
    address: str
    status: str
    status_label: str
    storage_capacity_m3: int | None
    opening_time: time | None
    closing_time: time | None
    sector: AreaRef
    territory: AreaRef
    province: AreaRef


class StationDetailProperties(StationProperties):
    products: list[str]
    services: list[str]
    suppliers: list[str]


class PointGeometry(Schema):
    type: Literal["Point"] = "Point"
    coordinates: Coordinates


class StationFeature(Schema):
    type: Literal["Feature"] = "Feature"
    id: str
    geometry: PointGeometry
    properties: StationProperties


class StationDetailFeature(StationFeature):
    properties: StationDetailProperties


class StationCollection(Schema):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    count: int
    truncated: bool
    features: list[StationFeature]


class BoundaryFeature(Schema):
    type: Literal["Feature"] = "Feature"
    id: str
    geometry: dict[str, Any]
    properties: AreaRef


class BoundaryCollection(Schema):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[BoundaryFeature]


class ErrorOut(Schema):
    detail: str
