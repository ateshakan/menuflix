from collections.abc import Callable
from pathlib import Path

import pytest
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client

from menu.models import Category, Dish

pytestmark = pytest.mark.django_db


def test_the_admin_uploads_a_photo(
    admin_client: Client,
    make_category: Callable[..., Category],
    make_photo: Callable[..., SimpleUploadedFile],
) -> None:
    response = admin_client.post(
        "/admin/menu/dish/add/",
        {
            "category": make_category().pk,
            "name": "Margherita",
            "price": "8.50",
            "position": 0,
            "photo": make_photo("margherita.jpg"),
        },
    )

    assert response.status_code == 302
    dish = Dish.objects.get()
    assert dish.photo.name.startswith("dishes/margherita")
    assert (Path(settings.MEDIA_ROOT) / dish.photo.name).is_file()


def test_a_file_that_is_not_an_image_is_refused(
    admin_client: Client, make_category: Callable[..., Category]
) -> None:
    not_a_photo = SimpleUploadedFile("notes.jpg", b"just some text")

    response = admin_client.post(
        "/admin/menu/dish/add/",
        {
            "category": make_category().pk,
            "name": "Margherita",
            "price": "8.50",
            "position": 0,
            "photo": not_a_photo,
        },
    )

    assert response.status_code == 200
    assert b"Upload a valid image" in response.content
    assert not Dish.objects.exists()


def test_a_photo_is_optional(make_dish: Callable[..., Dish]) -> None:
    dish = make_dish()

    dish.full_clean()

    assert not dish.photo


def test_the_admin_list_shows_a_thumbnail(
    admin_client: Client,
    make_dish: Callable[..., Dish],
    make_photo: Callable[..., SimpleUploadedFile],
) -> None:
    dish = make_dish(photo=make_photo("images_1.jfif"))

    response = admin_client.get("/admin/menu/dish/")

    assert f'<img src="{dish.photo.url}"'.encode() in response.content
