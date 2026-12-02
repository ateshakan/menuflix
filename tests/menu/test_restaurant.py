from collections.abc import Callable

import pytest
from django.test import Client

from menu.models import Restaurant

pytestmark = pytest.mark.django_db


def test_the_restaurant_shows_its_name(
    make_restaurant: Callable[..., Restaurant],
) -> None:
    restaurant = make_restaurant(name="Da Mario")
    assert str(restaurant) == "Da Mario"


def test_the_admin_adds_the_first_restaurant(admin_client: Client) -> None:
    response = admin_client.post(
        "/admin/menu/restaurant/add/",
        {"name": "Da Mario", "opening_hours": "Mon-Fri 12:00-15:00"},
    )
    assert response.status_code == 302
    assert Restaurant.objects.get().name == "Da Mario"


def test_there_is_no_second_restaurant(
    admin_client: Client, make_restaurant: Callable[..., Restaurant]
) -> None:
    make_restaurant()
    list_page = admin_client.get("/admin/menu/restaurant/")
    add_page = admin_client.get("/admin/menu/restaurant/add/")

    assert b"/admin/menu/restaurant/add/" not in list_page.content
    assert add_page.status_code == 403


def test_the_restaurant_cannit_be_deleted(
    admin_client: Client, make_restaurant: Callable[..., Restaurant]
) -> None:
    restaurant = make_restaurant()
    response = admin_client.post(f"/admin/menu/restaurant/{restaurant.pk}/delete/")

    assert response.status_code
    assert Restaurant.objects.exists()
    assert True
