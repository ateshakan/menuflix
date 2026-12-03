from collections.abc import Callable

import pytest
from django.core.exceptions import ValidationError
from django.test import Client
from pytest_django import DjangoAssertNumQueries

from menu.models import Category, Dish

pytestmark = pytest.mark.django_db


def test_a_vegan_dish_must_be_vegetarian_too(
    make_category: Callable[..., Category],
) -> None:
    dish = Dish(category=make_category(), name="Salad", price=7, is_vegan=True)

    with pytest.raises(ValidationError) as error:
        dish.full_clean()

    assert "is_vegetarian" in error.value.message_dict


def test_a_vegan_and_vegetarian_dish_is_fine(
    make_category: Callable[..., Category],
) -> None:
    dish = Dish(
        category=make_category(),
        name="Salad",
        price=7,
        is_vegan=True,
        is_vegetarian=True,
    )

    dish.full_clean()


def test_the_admin_explains_the_vegan_rule(
    admin_client: Client, make_category: Callable[..., Category]
) -> None:
    response = admin_client.post(
        "/admin/menu/dish/add/",
        {
            "category": make_category().pk,
            "name": "Salad",
            "price": "7.00",
            "position": 0,
            "is_available": "on",
            "is_vegan": "on",
        },
    )

    assert response.status_code == 200
    assert b"A vegan dish is vegetarian too" in response.content
    assert not Dish.objects.exists()


def test_the_menu_shows_the_badges(
    client: Client, make_dish: Callable[..., Dish]
) -> None:
    make_dish(name="Salad", is_vegetarian=True, is_vegan=True, is_gluten_free=True)
    make_dish(name="Margherita", is_vegetarian=True)

    content = client.get("/").content

    assert content.count(b'<span class="badge">Vegan</span>') == 1
    assert content.count(b'<span class="badge">Vegetarian</span>') == 1
    assert content.count(b'<span class="badge">Gluten-free</span>') == 1


@pytest.mark.parametrize(
    ("diet", "shown"),
    [
        ("vegetarian", {"Salad", "Margherita"}),
        ("vegan", {"Salad"}),
        ("gluten-free", {"Salad", "Steak"}),
        ("", {"Salad", "Margherita", "Steak"}),
        ("chocolate", {"Salad", "Margherita", "Steak"}),
    ],
)
def test_the_diet_filter(
    client: Client, make_dish: Callable[..., Dish], diet: str, shown: set[str]
) -> None:
    make_dish(name="Salad", is_vegetarian=True, is_vegan=True, is_gluten_free=True)
    make_dish(name="Margherita", is_vegetarian=True)
    make_dish(name="Steak", is_gluten_free=True)

    response = client.get("/", {"diet": diet})

    dishes = {dish.name for dish in response.context["dishes"]}
    assert dishes == shown


def test_the_chosen_filter_is_marked(client: Client) -> None:
    response = client.get("/", {"diet": "vegan"})

    assert b'href="/?diet=vegan" aria-current="page"' in response.content
    assert response.content.count(b'aria-current="page"') == 1


def test_the_filter_runs_no_extra_query(
    client: Client,
    make_dish: Callable[..., Dish],
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    for _ in range(3):
        make_dish(is_vegetarian=True)

    with django_assert_num_queries(2):
        client.get("/", {"diet": "vegetarian"})
