from collections.abc import Callable
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db.models import ProtectedError
from django.test import Client

from menu.models import Category, Dish

pytestmark = pytest.mark.django_db


def test_a_dish_shows_its_name(make_dish: Callable[..., Dish]) -> None:
    dish = make_dish(name="Margherita")

    assert str(dish) == "Margherita"


def test_dishes_come_by_position_then_name(
    make_category: Callable[..., Category], make_dish: Callable[..., Dish]
) -> None:
    pizzas = make_category(name="Pizzas")
    make_dish(category=pizzas, name="Marinara", position=2)
    make_dish(category=pizzas, name="Margherita", position=1)
    make_dish(category=pizzas, name="Diavola", position=2)

    names = [dish.name for dish in pizzas.dishes.all()]

    assert names == ["Margherita", "Diavola", "Marinara"]


def test_the_price_keeps_its_cents_exactly(make_dish: Callable[..., Dish]) -> None:
    dish = make_dish(price=Decimal("0.10") + Decimal("0.20"))

    dish.refresh_from_db()

    assert dish.price == Decimal("0.30")


def test_a_price_cannot_be_negative(make_category: Callable[..., Category]) -> None:
    dish = Dish(category=make_category(), name="Free money", price=Decimal("-1.00"))

    with pytest.raises(ValidationError) as error:
        dish.full_clean()

    assert "price" in error.value.message_dict


def test_a_category_with_dishes_cannot_be_deleted(
    make_dish: Callable[..., Dish],
) -> None:
    dish = make_dish()

    with pytest.raises(ProtectedError):
        dish.category.delete()


def test_the_admin_filters_dishes_by_category(
    admin_client: Client,
    make_category: Callable[..., Category],
    make_dish: Callable[..., Dish],
) -> None:
    pizzas = make_category(name="Pizzas")
    make_dish(category=pizzas, name="Margherita")
    make_dish(name="Tiramisu")

    response = admin_client.get("/admin/menu/dish/", {"category__id__exact": pizzas.pk})

    assert b"Margherita" in response.content
    assert b"Tiramisu" not in response.content


def test_the_admin_searches_dishes(
    admin_client: Client, make_dish: Callable[..., Dish]
) -> None:
    make_dish(name="Margherita", description="Tomato, mozzarella, basil")
    make_dish(name="Tiramisu", description="Coffee and mascarpone")

    response = admin_client.get("/admin/menu/dish/", {"q": "basil"})

    assert b"Margherita" in response.content
    assert b"Tiramisu" not in response.content


def test_the_category_page_shows_its_dishes(
    admin_client: Client,
    make_category: Callable[..., Category],
    make_dish: Callable[..., Dish],
) -> None:
    pizzas = make_category(name="Pizzas")
    make_dish(category=pizzas, name="Margherita")

    response = admin_client.get(f"/admin/menu/category/{pizzas.pk}/change/")

    assert b"Margherita" in response.content
