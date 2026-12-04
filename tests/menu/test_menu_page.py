from collections.abc import Callable
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from pytest_django import DjangoAssertNumQueries

from menu.models import Category, Dish, Restaurant

pytestmark = pytest.mark.django_db


def test_the_menu_shows_the_restaurant(
    client: Client, make_restaurant: Callable[..., Restaurant]
) -> None:
    make_restaurant(
        name="Da Mario",
        tagline="Wood-fired pizza",
        opening_hours="Mon-Fri 12-15\nSat 12-23",
    )

    response = client.get("/")

    assert response.status_code == 200
    assert b"Da Mario" in response.content
    assert b"Wood-fired pizza" in response.content
    assert b"Mon-Fri 12-15<br>Sat 12-23" in response.content


def test_the_menu_works_before_the_restaurant_exists(client: Client) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert b"Our menu" in response.content


def test_categories_and_dishes_come_in_order(
    client: Client,
    make_category: Callable[..., Category],
    make_dish: Callable[..., Dish],
) -> None:
    desserts = make_category(name="Desserts", position=2)
    starters = make_category(name="Starters", position=1)
    make_dish(category=desserts, name="Tiramisu")
    make_dish(category=starters, name="Olives", position=2)
    make_dish(category=starters, name="Bruschetta", position=1)

    content = client.get("/").content.decode()

    order = ["Starters", "Bruschetta", "Olives", "Desserts", "Tiramisu"]
    positions = [content.index(text) for text in order]
    assert positions == sorted(positions)


def test_a_category_without_dishes_is_left_out(
    client: Client,
    make_category: Callable[..., Category],
    make_dish: Callable[..., Dish],
) -> None:
    make_category(name="Soups")
    make_dish(name="Margherita")

    response = client.get("/")

    assert b"Margherita" in response.content
    assert b"Soups" not in response.content


def test_prices_show_in_euros_with_cents(
    client: Client, make_dish: Callable[..., Dish]
) -> None:
    make_dish(name="Espresso", price=Decimal("1.5"))

    response = client.get("/")

    assert "€1.50".encode() in response.content


def test_a_dish_shows_its_photo(
    client: Client,
    make_dish: Callable[..., Dish],
    make_photo: Callable[..., SimpleUploadedFile],
) -> None:
    dish = make_dish(photo=make_photo("pizza.jpg"))

    response = client.get("/")

    assert f'src="{dish.photo.url}"'.encode() in response.content


def test_html_in_a_dish_name_is_shown_as_text(
    client: Client, make_dish: Callable[..., Dish]
) -> None:
    make_dish(name="<b>Pizza</b>")

    response = client.get("/")

    assert b"&lt;b&gt;Pizza&lt;/b&gt;" in response.content
    assert b"<b>Pizza</b>" not in response.content


def test_the_menu_runs_three_queries_however_many_dishes(
    client: Client,
    make_restaurant: Callable[..., Restaurant],
    make_dish: Callable[..., Dish],
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    make_restaurant()
    for _ in range(5):
        make_dish()

    # The restaurant; the dishes with their categories; the allergens of all the
    # dishes at once (issue 010).
    with django_assert_num_queries(3):
        response = client.get("/")

    assert response.content.count(b'class="dish"') == 5
