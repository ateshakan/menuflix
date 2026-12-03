from django.contrib import admin
from django.db.models import QuerySet
from django.http import HttpRequest
from django.urls import reverse
from django.utils.html import format_html

from menu.models import Category, Dish, Restaurant
from menu.qr import menu_qr_svg, menu_url


class DishInline(admin.TabularInline):
    model = Dish
    fields = ["name", "price", "position", "is_available"]
    extra = 0


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "position"]
    list_editable = ["position"]
    inlines = [DishInline]


@admin.register(Dish)
class DishAdmin(admin.ModelAdmin):
    list_display = [
        "thumbnail",
        "name",
        "category",
        "price",
        "position",
        "is_available",
    ]
    list_display_links = ["thumbnail", "name"]
    list_editable = ["price", "position", "is_available"]
    list_filter = [
        "is_available",
        "category",
        "is_vegetarian",
        "is_vegan",
        "is_gluten_free",
    ]
    search_fields = ["name", "description"]
    list_select_related = ["category"]
    readonly_fields = ["thumbnail"]
    filter_horizontal = ["allergens"]
    actions = ["mark_sold_out", "mark_available"]

    @admin.display(description="Preview")
    def thumbnail(self, dish: Dish) -> str:
        if not dish.photo:
            return "-"
        return format_html('<img src="{}" alt="" width="80">', dish.photo.url)

    @admin.action(description="Mark the selected dishes as sold out")
    def mark_sold_out(self, request: HttpRequest, queryset: QuerySet[Dish]) -> None:
        count = queryset.update(is_available=False)
        self.message_user(request, f"{count} dish(es) marked as sold out.")

    @admin.action(description="Mark the selected dishes as available")
    def mark_available(self, request: HttpRequest, queryset: QuerySet[Dish]) -> None:
        count = queryset.update(is_available=True)
        self.message_user(request, f"{count} dish(es) marked as available.")


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ["name", "address", "phone"]
    readonly_fields = ["qr_code"]

    @admin.display(description="QR code")
    def qr_code(self, restaurant: Restaurant) -> str:
        return format_html(
            '{}<p><a href="{}">{}</a></p><p><a href="{}">Print a table card</a></p>',
            menu_qr_svg(),
            menu_url(),
            menu_url(),
            reverse("table_card"),
        )

    def has_add_permission(self, request: HttpRequest) -> bool:
        # One restaurant only: the "Add" button disappears once it exists.
        return not Restaurant.objects.exists()

    def has_delete_permission(
        self, request: HttpRequest, obj: Restaurant | None = None
    ) -> bool:
        # The menu page needs it, so nobody may delete it.
        return False
