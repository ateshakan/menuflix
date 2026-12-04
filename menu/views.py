from django.contrib.admin.views.decorators import staff_member_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from menu.models import Dish, Restaurant
from menu.qr import menu_qr_svg, menu_url


def menu(request: HttpRequest) -> HttpResponse:
    dishes = (
        Dish.objects.select_related("category")
        .prefetch_related("allergens")
        .order_by("category__position", "category__name", "position", "name")
    )
    # ?diet=vegan in the URL shows only the vegan dishes. Anything else shows all.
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
    dishes = Dish.objects.select_related("category").prefetch_related("allergens")
    dish = get_object_or_404(dishes, pk=pk)
    return render(request, "menu/dish_detail.html", {"dish": dish})


@staff_member_required
def table_card(request: HttpRequest) -> HttpResponse:
    return render(
        request,
        "menu/table_card.html",
        {
            "restaurant": Restaurant.objects.first(),
            "qr_svg": menu_qr_svg(),
            "menu_url": menu_url(),
        },
    )
