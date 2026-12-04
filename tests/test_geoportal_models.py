import pytest
from django.contrib.gis.geos import MultiPolygon, Point, Polygon
from django.db import IntegrityError
from django.db.models import ProtectedError

from apps.geoportal.models import Operator, Province, Sector, Station, StationType, Territory

pytestmark = pytest.mark.django_db

SQUARE = MultiPolygon(Polygon(((0, 0), (0, 1), (1, 1), (1, 0), (0, 0))), srid=4326)
CENTER = Point(0.5, 0.5, srid=4326)


def make_area(model, code, name, **extra):
    return model.objects.create(code=code, name=name, boundary=SQUARE, centroid=CENTER, **extra)


@pytest.fixture
def sector():
    province = make_area(Province, "P01", "Équatelle")
    territory = make_area(Territory, "P01-T01", "Val-Bambac", province=province)
    return make_area(Sector, "P01-T01-S01", "Mbamwance", territory=territory)


@pytest.fixture
def station(sector):
    return Station.objects.create(
        code="ST001",
        name="PétroDrissu Mbamwance",
        station_type=StationType.objects.create(name="Station-service"),
        operator=Operator.objects.create(name="PétroDrissu SA"),
        sector=sector,
        address="1, avenue des Manguiers, Mbamwance",
        location=CENTER,
    )


def test_station_exposes_its_territory_and_province(station, sector):
    assert station.territory == sector.territory
    assert station.province == sector.territory.province


def test_deleting_a_province_with_children_is_blocked(sector):
    with pytest.raises(ProtectedError):
        sector.territory.province.delete()


def test_deleting_a_sector_with_stations_is_blocked(station):
    with pytest.raises(ProtectedError):
        station.sector.delete()


def test_province_names_are_unique_case_insensitively():
    make_area(Province, "P01", "Équatelle")
    with pytest.raises(IntegrityError):
        make_area(Province, "P02", "équatelle")


def test_same_territory_name_is_allowed_in_another_province():
    first = make_area(Province, "P01", "Équatelle")
    second = make_area(Province, "P02", "Lomarais")
    make_area(Territory, "P01-T01", "Val-Bambac", province=first)

    make_area(Territory, "P02-T01", "Val-Bambac", province=second)

    assert Territory.objects.filter(name="Val-Bambac").count() == 2


def test_models_are_displayed_by_name(station, sector):
    assert str(station) == "PétroDrissu Mbamwance"
    assert str(sector) == "Mbamwance"
    assert str(station.station_type) == "Station-service"


def test_station_defaults_to_operational(station):
    assert station.status == Station.Status.OPERATIONAL
