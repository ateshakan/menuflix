"""Fixtures shared by every test file.

pytest finds this file by itself: a test asks for a fixture by naming it as an
argument, with no import. Issues add their `make_*` fixtures here, starting with
`make_category` in issue 002.
"""

import io
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from pytest_django import Settings

from menu.models import Category, Dish, Restaurant


@pytest.fixture(autouse=True)
def _media_root_in_tmp_path(settings: Settings, tmp_path: Path) -> None:
    # Photos uploaded by tests go to a temporary folder that pytest deletes,
    # never to your real var/media/.
    settings.MEDIA_ROOT = tmp_path / "media"


@pytest.fixture
def make_category(db: None) -> Callable[..., Category]:
    """Make a category: `make_category()`, or `make_category(name="Pizzas")`."""

    def make(**fields: Any) -> Category:
        fields.setdefault("name", f"Category {Category.objects.count() + 1}")
        return Category.objects.create(**fields)

    return make


@pytest.fixture
def make_dish(make_category: Callable[..., Category]) -> Callable[..., Dish]:
    """Make a dish: `make_dish()`, or `make_dish(name="Margherita", position=1)`.

    Without a `category`, each dish gets a new one of its own.
    """

    def make(**fields: Any) -> Dish:
        fields.setdefault("name", f"Dish {Dish.objects.count() + 1}")
        fields.setdefault("price", Decimal("10.00"))
        if "category" not in fields:
            fields["category"] = make_category()
        return Dish.objects.create(**fields)

    return make


@pytest.fixture
def make_photo() -> Callable[..., SimpleUploadedFile]:
    """make a small JPEG, as if a browser uploaded it: `make_photo("pizza.jpg")`."""

    def make(name: str = "photo.jpg") -> SimpleUploadedFile:
        buffer = io.BytesIO()
        Image.new("RGB", (40, 30), "orange").save(buffer, "JPEG")
        return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/jpeg")

    return make


@pytest.fixture
def make_restaurant(db: None) -> Callable[..., Restaurant]:
    """
    Make the restaurant: `make_restaurant(name="Da Mario)`
    """

    def make(**fields: Any) -> Restaurant:
        fields.setdefault("name", "Trattoria test")
        return Restaurant.objects.create(**fields)

    return make
