import json

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

pytestmark = pytest.mark.django_db


@pytest.fixture
def logged_client(client):
    user = get_user_model().objects.create_user(email="carte@example.org", password="x" * 12)
    client.force_login(user)
    return client


def map_config(response) -> dict:
    html = response.content.decode()
    start = html.index('<script id="map-config" type="application/json">')
    payload = html[start:].split(">", 1)[1].split("</script>", 1)[0]
    return json.loads(payload)


def test_map_page_embeds_configuration(logged_client):
    response = logged_client.get(reverse("geoportal:map"))

    assert response.status_code == 200
    config = map_config(response)
    assert config["api"] == "/api"
    assert set(config["typeStyles"]) == {"Station-service", "Dépôt", "Détaillant"}


def test_map_has_no_tile_layer_by_default(logged_client):
    config = map_config(logged_client.get(reverse("geoportal:map")))

    assert config["tiles"]["url"] == ""


def test_tile_layer_is_configurable(logged_client, settings):
    settings.MAP_TILE_URL = "https://tile.example.org/{z}/{x}/{y}.png"

    config = map_config(logged_client.get(reverse("geoportal:map")))

    assert config["tiles"]["url"] == settings.MAP_TILE_URL


def test_map_uses_self_hosted_libraries(logged_client):
    html = logged_client.get(reverse("geoportal:map")).content.decode()

    assert "/static/vendor/leaflet/leaflet.js" in html
    assert "unpkg.com" not in html
    assert "cdn.jsdelivr.net" not in html
