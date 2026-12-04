import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command

from apps.geoportal.models import Province, Sector, Station, StationType, Territory

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def demo_data():
    call_command("load_demo_data", verbosity=0)


@pytest.fixture
def api(client):
    user = get_user_model().objects.create_user(email="api@example.org", password="x" * 12)
    client.force_login(user)
    return client


# --- Accès ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "url", ["/api/provinces", "/api/stations", "/api/stations/ST001", "/api/boundaries/province"]
)
def test_endpoints_require_authentication(client, url):
    assert client.get(url).status_code == 401


def test_docs_are_reserved_to_staff(api):
    assert api.get("/api/docs").status_code == 302


# --- Référentiel ----------------------------------------------------------------------------


def test_lists_provinces_with_centroid_and_bbox(api):
    data = api.get("/api/provinces").json()

    assert len(data) == 12
    first = data[0]
    assert set(first) == {"code", "name", "parent_code", "centroid", "bbox"}
    min_x, min_y, max_x, max_y = first["bbox"]
    assert min_x <= first["centroid"][0] <= max_x
    assert min_y <= first["centroid"][1] <= max_y


def test_filters_territories_by_province(api):
    province = Province.objects.get(code="P03")

    data = api.get("/api/territories", {"province": "P03"}).json()

    assert len(data) == province.territories.count()
    assert {t["parent_code"] for t in data} == {"P03"}


def test_filters_sectors_by_territory(api):
    territory = Territory.objects.order_by("code")[0]

    data = api.get("/api/sectors", {"territory": territory.code}).json()

    assert len(data) == territory.sectors.count()


def test_returns_simplified_boundaries_as_geojson(api):
    data = api.get("/api/boundaries/territory", {"parent": "P01"}).json()

    assert data["type"] == "FeatureCollection"
    assert len(data["features"]) == Territory.objects.filter(province__code="P01").count()
    assert data["features"][0]["geometry"]["type"] in {"Polygon", "MultiPolygon"}


def test_rejects_unknown_boundary_level(api):
    assert api.get("/api/boundaries/country").status_code == 422


# --- Points de distribution -----------------------------------------------------------------


def test_lists_all_stations_as_geojson(api):
    data = api.get("/api/stations").json()

    assert data["type"] == "FeatureCollection"
    assert data["count"] == Station.objects.count() == len(data["features"])
    assert data["truncated"] is False
    feature = data["features"][0]
    assert feature["geometry"]["type"] == "Point"
    assert {"sector", "territory", "province", "status_label"} <= set(feature["properties"])


def test_station_list_runs_a_single_query(api, django_assert_num_queries):
    api.get("/api/provinces")  # charge la session et l'utilisateur
    with django_assert_num_queries(3):  # session + utilisateur + stations
        api.get("/api/stations")


@pytest.mark.parametrize(
    ("param", "lookup"),
    [
        ("province", "sector__territory__province__code"),
        ("territory", "sector__territory__code"),
        ("sector", "sector__code"),
    ],
)
def test_filters_stations_by_area(api, param, lookup):
    station = Station.objects.select_related("sector__territory__province").order_by("code")[0]
    code = {
        "province": station.sector.territory.province.code,
        "territory": station.sector.territory.code,
        "sector": station.sector.code,
    }[param]

    data = api.get("/api/stations", {param: code}).json()

    assert data["count"] == Station.objects.filter(**{lookup: code}).count() > 0


def test_filters_stations_by_type(api):
    depot = StationType.objects.get(name="Dépôt")

    data = api.get("/api/stations", {"type": depot.id}).json()

    assert data["count"] == depot.stations.count()
    assert {f["properties"]["type"] for f in data["features"]} == {"Dépôt"}


def test_lists_station_types(api):
    data = api.get("/api/station-types").json()

    assert {t["name"] for t in data} == {"Station-service", "Dépôt", "Détaillant"}


def test_filters_stations_by_status(api):
    data = api.get("/api/stations", {"status": "closed"}).json()

    assert data["count"] == Station.objects.filter(status="closed").count()
    assert {f["properties"]["status"] for f in data["features"]} <= {"closed"}


def test_rejects_unknown_status(api):
    assert api.get("/api/stations", {"status": "inconnu"}).status_code == 422


def test_searches_stations_by_name_or_operator(api):
    data = api.get("/api/stations", {"q": "pétrodrissu"}).json()

    assert data["count"] == Station.objects.filter(operator__name__icontains="PétroDrissu").count()


def test_filters_stations_inside_a_bounding_box(api):
    sector = Sector.objects.filter(stations__isnull=False).order_by("code")[0]
    bbox = ",".join(str(v) for v in sector.boundary.extent)

    data = api.get("/api/stations", {"bbox": bbox}).json()

    codes = {f["id"] for f in data["features"]}
    assert set(sector.stations.values_list("code", flat=True)) <= codes
    assert len(codes) < Station.objects.count()


@pytest.mark.parametrize("bbox", ["1,2,3", "a,b,c,d", "10,0,5,1", "0,0,200,1"])
def test_rejects_invalid_bounding_box(api, bbox):
    assert api.get("/api/stations", {"bbox": bbox}).status_code == 422


def test_limit_truncates_results(api):
    data = api.get("/api/stations", {"limit": 5}).json()

    assert data["count"] == 5
    assert data["truncated"] is True


def test_station_detail_includes_products_and_services(api):
    data = api.get("/api/stations/ST001").json()

    assert data["id"] == "ST001"
    assert data["properties"]["products"]
    assert "services" in data["properties"]


def test_unknown_station_returns_404(api):
    response = api.get("/api/stations/INCONNU")

    assert response.status_code == 404
    assert response.json() == {"detail": "Point introuvable."}


def test_committed_openapi_schema_is_up_to_date():
    import json
    from pathlib import Path

    from django.conf import settings

    from apps.geoportal.api import api as ninja_api

    committed = json.loads((Path(settings.BASE_DIR) / "docs" / "openapi.json").read_text())

    assert committed == json.loads(json.dumps(ninja_api.get_openapi_schema())), (
        "Schéma obsolète : lancer `python manage.py export_openapi_schema "
        "--api apps.geoportal.api.api --indent 2 --output docs/openapi.json`"
    )


def test_docs_are_served_to_staff_without_cdn(client):
    staff = get_user_model().objects.create_user(
        email="staff@example.org", password="x" * 12, is_staff=True
    )
    client.force_login(staff)

    html = client.get("/api/docs").content.decode()

    assert "swagger" in html.lower()
    assert "cdn.jsdelivr.net" not in html
