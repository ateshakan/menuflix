from collections.abc import Callable

import pytest
from django.core.exceptions import ValidationError
from django.test import Client

from menu.models import Category

pytestmark = pytest.mark.django_db


def test_a_category_shows_its_name(make_category: Callable[..., Category]) -> None:
    category = make_category(name="Pizzas")

    assert str(category) == "Pizzas"


def test_categories_come_by_position_then_name(
    make_category: Callable[..., Category],
) -> None:
    make_category(name="Desserts", position=3)
    make_category(name="Starters", position=1)
    make_category(name="Pizzas", position=2)
    make_category(name="Pasta", position=2)

    names = [category.name for category in Category.objects.all()]

    assert names == ["Starters", "Pasta", "Pizzas", "Desserts"]


def test_two_categories_cannot_have_the_same_name(
    make_category: Callable[..., Category],
) -> None:
    make_category(name="Pizzas")

    with pytest.raises(ValidationError):
        Category(name="Pizzas").full_clean()


def test_the_admin_lists_the_categories(
    admin_client: Client, make_category: Callable[..., Category]
) -> None:
    make_category(name="Pizzas")
    make_category(name="Desserts")

    response = admin_client.get("/admin/menu/category/")

    assert response.status_code == 200
    assert b"Pizzas" in response.content
    assert b"Desserts" in response.content


def test_the_admin_adds_a_category(admin_client: Client) -> None:
    response = admin_client.post(
        "/admin/menu/category/add/",
        {
            "name": "Drinks",
            "position": 4,
            # The dishes inline (issue 003) sends how many dish rows the form has.
            "dishes-TOTAL_FORMS": 0,
            "dishes-INITIAL_FORMS": 0,
        },
    )

    assert response.status_code == 302
    assert Category.objects.get().name == "Drinks"
