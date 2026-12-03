from collections.abc import Callable

import pytest
from django.test import Client
from pytest_django import DjangoAssertNumQueries

from menu.models import Allergen, Category, Dish

pytestmark = pytest.mark.django_db


def test_the_14_eu_allergens_are_in_the_database() -> None:
    # The data migration created them, in the test database too.
    names = [allergen.name for allergen in Allergen.objects.all()]

    assert len(names) == 14
    assert names[:3] == ["Celery", "Cereals containing gluten", "Crustaceans"]


def test_a_dish_has_allergens(make_dish: Callable[..., Dish]) -> None:
    dish = make_dish()

    dish.allergens.add(Allergen.objects.get(name="Eggs"))
    dish.allergens.add(Allergen.objects.get(name="Milk"))

    assert [allergen.name for allergen in dish.allergens.all()] == ["Eggs", "Milk"]
    assert list(Allergen.objects.get(name="Milk").dishes.all()) == [dish]


def test_the_menu_shows_what_a_dish_contains(
    client: Client, make_dish: Callable[..., Dish]
) -> None:
    carbonara = make_dish(name="Carbonara")
    carbonara.allergens.set(Allergen.objects.filter(name__in=["Eggs", "Milk"]))
    make_dish(name="Olives")

    response = client.get("/")

    assert b"Contains: eggs, milk" in response.content
    assert response.content.count(b"Contains:") == 1


def test_the_menu_always_says_to_ask_the_staff(client: Client) -> None:
    # Even before anyone has filled in the restaurant's details.
    response = client.get("/")

    assert b"Please ask our staff." in response.content


def test_the_dish_page_lists_the_allergens(
    client: Client, make_dish: Callable[..., Dish]
) -> None:
    dish = make_dish()
    dish.allergens.set(Allergen.objects.filter(name__in=["Fish", "Celery"]))

    response = client.get(dish.get_absolute_url())

    assert b"<li>Celery</li>" in response.content
    assert b"<li>Fish</li>" in response.content


def test_the_dish_page_says_when_there_are_none(
    client: Client, make_dish: Callable[..., Dish]
) -> None:
    dish = make_dish()

    response = client.get(dish.get_absolute_url())

    assert b"None of the 14 EU allergens." in response.content


def test_the_admin_saves_the_allergens(
    admin_client: Client, make_category: Callable[..., Category]
) -> None:
    eggs = Allergen.objects.get(name="Eggs")
    milk = Allergen.objects.get(name="Milk")

    response = admin_client.post(
        "/admin/menu/dish/add/",
        {
            "category": make_category().pk,
            "name": "Carbonara",
            "price": "12.00",
            "position": 0,
            "is_available": "on",
            "allergens": [eggs.pk, milk.pk],
        },
    )

    assert response.status_code == 302
    assert set(Dish.objects.get().allergens.all()) == {eggs, milk}


def test_allergens_add_one_query_however_many_dishes(
    client: Client,
    make_dish: Callable[..., Dish],
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    milk = Allergen.objects.get(name="Milk")
    for _ in range(4):
        make_dish().allergens.add(milk)

    # The restaurant, the dishes, and one query for every dish's allergens.
    with django_assert_num_queries(3):
        response = client.get("/")

    assert response.content.count(b"Contains: milk") == 4
