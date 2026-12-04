import pytest
from django.core.management import CommandError, call_command
from django.db.models import F

from apps.geoportal.models import Province, Sector, Station, Territory

pytestmark = pytest.mark.django_db


def test_loads_the_whole_demo_country():
    call_command("load_demo_data")

    assert Province.objects.count() == 12
    assert Territory.objects.count() == 50
    assert Sector.objects.count() == 172
    assert Station.objects.count() == 48


def test_is_idempotent():
    call_command("load_demo_data")
    call_command("load_demo_data")

    assert Province.objects.count() == 12
    assert Station.objects.count() == 48


def test_every_station_lies_inside_its_sector():
    call_command("load_demo_data")

    outside = Station.objects.exclude(location__within=F("sector__boundary"))
    assert not outside.exists()


def test_every_sector_lies_inside_its_province():
    call_command("load_demo_data")

    for sector in Sector.objects.select_related("territory__province"):
        province = sector.territory.province.boundary
        assert province.buffer(1e-4).contains(sector.boundary), sector.code


def test_missing_directory_is_reported(tmp_path):
    with pytest.raises(CommandError):
        call_command("load_demo_data", directory=tmp_path / "absent")
