from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from menu.models import Dish, Restaurant


def menu(request: HttpRequest) -> HttpResponse:
    dishes = Dish.objects.select_related("category").order_by(
        "category__position", "category__name", "position", "name"
    )
    return render(
        request,
        "menu/menu.html",
        {
            "restaurant": Restaurant.objects.first(),
            "dishes": dishes,
        },
    )
