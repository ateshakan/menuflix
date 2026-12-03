from collections.abc import Callable
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from pytest_django import DjangoAssertNumQueries

from menu.models import Category, Dish

pytestmark = pytest.mark.django_db


def test_the_dish_page_shows_the_dish(
    client: Client,
    make_category: Callable[..., Category],
    make_dish: Callable[..., Dish],
    make_photo: Callable[..., SimpleUploadedFile],
) -> None:
    dish = make_dish(
        category=make_category(name="Pizzas"),
        name="Margherita",
        description="Tomato, mozzarella, basil",
        price=Decimal("8.50"),
        photo=make_photo("margherita.jpg"),
    )

    response = client.get(f"/dishes/{dish.pk}/")

    assert response.status_code == 200
    for text in ["Pizzas", "Margherita", "Tomato, mozzarella, basil", "€8.50"]:
        assert text.encode() in response.content
    assert f'src="{dish.photo.url}"'.encode() in response.content


def test_a_dish_that_does_not_exist_is_a_404(client: Client) -> None:
    response = client.get("/dishes/999/")

    assert response.status_code == 404


def test_the_menu_links_to_each_dish(
    client: Client, make_dish: Callable[..., Dish]
) -> None:
    dish = make_dish()

    response = client.get("/")

    assert f'href="/dishes/{dish.pk}/"'.encode() in response.content


def test_the_dish_page_links_back_to_its_category(
    client: Client, make_dish: Callable[..., Dish]
) -> None:
    dish = make_dish()

    response = client.get(dish.get_absolute_url())

    assert f'href="/#category-{dish.category.pk}"'.encode() in response.content


def test_the_admin_has_a_view_on_site_link(
    admin_client: Client, make_dish: Callable[..., Dish]
) -> None:
    dish = make_dish()

    response = admin_client.get(f"/admin/menu/dish/{dish.pk}/change/")

    assert b"View on site" in response.content


def test_the_dish_page_runs_two_queries(
    client: Client,
    make_dish: Callable[..., Dish],
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    dish = make_dish()

    # The dish and its category, together; then its allergens (issue 010).
    with django_assert_num_queries(2):
        client.get(dish.get_absolute_url())
