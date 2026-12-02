from collections.abc import Callable

import pytest
from django.test import Client

from menu.models import Dish

pytestmark = pytest.mark.django_db


def test_a_new_dish_is_available(make_dish: Callable[..., Dish]) -> None:
    dish = make_dish()

    assert dish.is_available


def test_a_sold_out_dish_stays_on_the_menu_greyed_out(
    client: Client, make_dish: Callable[..., Dish]
) -> None:
    make_dish(name="Lasagne", is_available=False)
    make_dish(name="Margherita")

    response = client.get("/")

    assert b"Lasagne" in response.content
    assert response.content.count(b'class="dish sold-out"') == 1
    assert response.content.count(b"Sold out") == 1


def test_the_dish_page_says_sold_out(
    client: Client, make_dish: Callable[..., Dish]
) -> None:
    dish = make_dish(is_available=False)

    response = client.get(dish.get_absolute_url())

    assert b"Sold out today" in response.content


def test_the_admin_marks_dishes_as_sold_out(
    admin_client: Client, make_dish: Callable[..., Dish]
) -> None:
    lasagne = make_dish(name="Lasagne")
    carbonara = make_dish(name="Carbonara")
    margherita = make_dish(name="Margherita")

    response = admin_client.post(
        "/admin/menu/dish/",
        {"action": "mark_sold_out", "_selected_action": [lasagne.pk, carbonara.pk]},
        follow=True,
    )

    assert b"2 dish(es) marked as sold out." in response.content
    sold_out = Dish.objects.filter(is_available=False)
    assert set(sold_out) == {lasagne, carbonara}
    margherita.refresh_from_db()
    assert margherita.is_available


def test_the_admin_marks_dishes_as_available_again(
    admin_client: Client, make_dish: Callable[..., Dish]
) -> None:
    lasagne = make_dish(is_available=False)

    admin_client.post(
        "/admin/menu/dish/",
        {"action": "mark_available", "_selected_action": [lasagne.pk]},
    )

    lasagne.refresh_from_db()
    assert lasagne.is_available


def test_the_admin_filters_sold_out_dishes(
    admin_client: Client, make_dish: Callable[..., Dish]
) -> None:
    make_dish(name="Lasagne", is_available=False)
    make_dish(name="Margherita")

    response = admin_client.get("/admin/menu/dish/", {"is_available__exact": "0"})

    assert b"Lasagne" in response.content
    assert b"Margherita" not in response.content
