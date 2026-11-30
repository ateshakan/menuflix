"""Skeleton smoke tests: the public home page and the admin."""

import pytest
from django.apps import apps
from django.contrib import admin
from django.db.models import Model
from django.test import Client
from django.urls import reverse

pytestmark = pytest.mark.django_db


def test_home_page_is_public(client: Client) -> None:
    # Guests never log in: they scan a QR code and read the menu.
    response = client.get("/")

    assert response.status_code == 200


def test_admin_needs_a_login(client: Client) -> None:
    response = client.get("/admin/")

    assert response.status_code == 302
    assert response["Location"] == "/admin/login/?next=/admin/"


def test_admin_login_page_opens(client: Client) -> None:
    response = client.get("/admin/login/")

    assert response.status_code == 200
    assert b'name="password"' in response.content


def test_admin_has_our_title(admin_client: Client) -> None:
    response = admin_client.get("/admin/")

    assert b"Menuflix admin" in response.content


@pytest.mark.parametrize(
    "model",
    [model for model in apps.get_models() if admin.site.is_registered(model)],
    ids=lambda model: model._meta.label,
)
def test_admin_opens_every_changelist(admin_client: Client, model: type[Model]) -> None:
    # Every model in the admin, including the ones later issues add: each list page
    # must open without an error.
    opts = model._meta
    url = reverse(f"admin:{opts.app_label}_{opts.model_name}_changelist")

    assert admin_client.get(url).status_code == 200
