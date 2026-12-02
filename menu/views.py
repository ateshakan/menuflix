from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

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


def dish_detail(request: HttpRequest, pk: int) -> HttpResponse:
    dish = get_object_or_404(Dish.objects.select_related("category"), pk=pk)
    return render(request, "menu/dish_detail.html", {"dish": dish})
