import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.urls import reverse

pytestmark = pytest.mark.django_db

User = get_user_model()
PASSWORD = "Fleuve-Drissu-2026"  # noqa: S105


@pytest.fixture
def user():
    return User.objects.create_user(
        email="awa@example.org", password=PASSWORD, first_name="Awa", last_name="Lukasse"
    )


def signup_payload(**overrides):
    return {
        "first_name": "Awa",
        "last_name": "Lukasse",
        "email": "awa@example.org",
        "password1": PASSWORD,
        "password2": PASSWORD,
        **overrides,
    }


# --- Modèle ---------------------------------------------------------------------------------


def test_email_is_normalized_to_lowercase():
    user = User.objects.create_user(email="Awa@Example.ORG", password=PASSWORD)

    assert user.email == "awa@example.org"


def test_email_is_unique_case_insensitively(user):
    with pytest.raises(IntegrityError):
        User.objects.create(email="AWA@example.org")


# --- Inscription ----------------------------------------------------------------------------


def test_signup_creates_account_and_logs_in(client):
    response = client.post(reverse("accounts:signup"), signup_payload(), follow=True)

    assert response.redirect_chain[-1][0] == reverse("geoportal:map")
    assert response.context["user"].is_authenticated
    assert User.objects.get().get_full_name() == "Awa Lukasse"
    assert "Bienvenue" in response.content.decode()


def test_signup_enforces_password_validators(client):
    response = client.post(
        reverse("accounts:signup"), signup_payload(password1="1234", password2="1234")
    )

    assert response.status_code == 200
    assert response.context["form"].errors["password2"]
    assert not User.objects.exists()


def test_signup_rejects_existing_email_whatever_the_case(client, user):
    response = client.post(reverse("accounts:signup"), signup_payload(email="AWA@example.org"))

    assert response.status_code == 200
    assert "Un compte existe déjà" in response.context["form"].errors["email"][0]
    assert User.objects.count() == 1


def test_signup_requires_names(client):
    response = client.post(reverse("accounts:signup"), signup_payload(first_name=""))

    assert response.context["form"].errors["first_name"]


def test_signup_page_redirects_logged_in_user(client, user):
    client.force_login(user)

    response = client.get(reverse("accounts:signup"))

    assert response.status_code == 302


# --- Connexion / déconnexion ----------------------------------------------------------------


def test_login_with_valid_credentials_redirects_to_next(client, user):
    map_url = reverse("geoportal:map")

    response = client.post(
        f"{reverse('accounts:login')}?next={map_url}",
        {"username": "AWA@example.org", "password": PASSWORD, "next": map_url},
    )

    assert response.status_code == 302
    assert response.url == map_url


def test_login_ignores_external_next_url(client, user):
    response = client.post(
        reverse("accounts:login"),
        {"username": user.email, "password": PASSWORD, "next": "https://evil.example/"},
    )

    assert response.url == reverse("geoportal:map")


def test_login_failure_rerenders_form_with_generic_error(client, user):
    response = client.post(
        reverse("accounts:login"), {"username": user.email, "password": "mauvais"}
    )

    assert response.status_code == 200
    assert "Adresse email ou mot de passe incorrect." in response.content.decode()


def test_logout_requires_post(client, user):
    client.force_login(user)

    assert client.get(reverse("accounts:logout")).status_code == 405

    response = client.post(reverse("accounts:logout"), follow=True)
    assert not response.context["user"].is_authenticated


def test_account_is_locked_after_repeated_failures(client, user):
    for _ in range(5):
        client.post(reverse("accounts:login"), {"username": user.email, "password": "mauvais"})

    response = client.post(
        reverse("accounts:login"), {"username": user.email, "password": PASSWORD}
    )

    assert response.status_code == 429
    assert "Trop de tentatives" in response.content.decode()


# --- Accès ----------------------------------------------------------------------------------


def test_map_requires_authentication(client):
    response = client.get(reverse("geoportal:map"))

    assert response.status_code == 302
    assert response.url.startswith(reverse("accounts:login"))


def test_home_is_public(client):
    assert client.get(reverse("core:home")).status_code == 200


def test_unknown_page_uses_custom_404(client):
    response = client.get("/page-qui-n-existe-pas/")

    assert response.status_code == 404
    assert "Page introuvable" in response.content.decode()


def test_create_superuser_sets_admin_flags():
    admin = User.objects.create_superuser(email="admin@example.org", password=PASSWORD)

    assert admin.is_staff and admin.is_superuser


def test_create_superuser_refuses_non_staff():
    with pytest.raises(ValueError, match="superutilisateur"):
        User.objects.create_superuser(email="admin@example.org", password=PASSWORD, is_staff=False)


def test_create_user_requires_an_email():
    with pytest.raises(ValueError, match="email"):
        User.objects.create_user(email="", password=PASSWORD)


def test_user_is_displayed_by_full_name_or_email(user):
    assert str(user) == "Awa Lukasse"
    assert str(User(email="sans.nom@example.org")) == "sans.nom@example.org"
