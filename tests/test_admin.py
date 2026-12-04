import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.urls import reverse

pytestmark = pytest.mark.django_db

CHANGELISTS = [
    "accounts_user",
    "geoportal_province",
    "geoportal_territory",
    "geoportal_sector",
    "geoportal_station",
    "geoportal_stationtype",
    "geoportal_operator",
    "geoportal_product",
    "geoportal_service",
    "geoportal_supplier",
]


@pytest.fixture
def admin_client(client):
    call_command("load_demo_data", verbosity=0)
    admin = get_user_model().objects.create_superuser(email="admin@example.org", password="x" * 12)
    client.force_login(admin)
    return client


@pytest.mark.parametrize("name", CHANGELISTS)
def test_admin_changelists_render(admin_client, name):
    response = admin_client.get(reverse(f"admin:{name}_changelist"))

    assert response.status_code == 200


def test_station_change_form_renders(admin_client):
    from apps.geoportal.models import Station

    station = Station.objects.order_by("code")[0]

    response = admin_client.get(reverse("admin:geoportal_station_change", args=[station.pk]))

    assert response.status_code == 200


def test_admin_user_search_by_email(admin_client):
    response = admin_client.get(reverse("admin:accounts_user_changelist"), {"q": "admin@"})

    assert response.status_code == 200
    assert "admin@example.org" in response.content.decode()
