from collections.abc import Callable

import pytest
from django.test import Client
from pytest_django import Settings

from menu.models import Restaurant
from menu.qr import menu_qr_svg, menu_url

pytestmark = pytest.mark.django_db


def test_the_qr_code_holds_the_menu_address(settings: Settings) -> None:
    settings.SITE_URL = "http://192.168.1.20:8000"

    assert menu_url() == "http://192.168.1.20:8000/"


def test_the_qr_code_is_an_svg() -> None:
    svg = menu_qr_svg()

    assert svg.startswith("<svg")
    assert svg.endswith("</svg>")


def test_the_restaurant_page_shows_the_qr_code(
    admin_client: Client,
    make_restaurant: Callable[..., Restaurant],
    settings: Settings,
) -> None:
    # Fixed here, so the test passes whatever your .env says (issue 012 changes it).
    settings.SITE_URL = "http://192.168.1.20:8000"
    restaurant = make_restaurant()

    response = admin_client.get(f"/admin/menu/restaurant/{restaurant.pk}/change/")

    assert b"<svg" in response.content
    assert b'href="http://192.168.1.20:8000/"' in response.content
    assert b'href="/table-card/"' in response.content


def test_the_table_card_is_for_staff_only(client: Client) -> None:
    response = client.get("/table-card/")

    assert response.status_code == 302
    assert response["Location"].startswith("/admin/login/")


def test_the_table_card_shows_the_name_and_the_qr_code(
    admin_client: Client, make_restaurant: Callable[..., Restaurant]
) -> None:
    make_restaurant(name="Da Mario")

    response = admin_client.get("/table-card/")

    assert response.status_code == 200
    assert b"Da Mario" in response.content
    assert b"<svg" in response.content
    assert b"Scan for the menu" in response.content
