from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from menu.models import Dish, Restaurant


def menu(request: HttpRequest) -> HttpResponse:
    dishes = Dish.objects.select_related("category").order_by(
        "category__position", "category__name", "position", "name"
    )
    diet = request.GET.get("diet", "")
    if diet == "vegetarian":
        dishes = dishes.filter(is_vegetarian=True)
    elif diet == "vegan":
        dishes = dishes.filter(is_vegan=True)
    elif diet == "gluten-free":
        dishes = dishes.filter(is_gluten_free=True)
    else:
        diet = ""

    return render(
        request,
        "menu/menu.html",
        {"restaurant": Restaurant.objects.first(), "dishes": dishes, "diet": diet},
    )


def dish_detail(request: HttpRequest, pk: int) -> HttpResponse:
    dish = get_object_or_404(Dish.objects.select_related("category"), pk=pk)
    return render(request, "menu/dish_detail.html", {"dish": dish})
