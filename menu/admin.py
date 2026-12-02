from django.contrib import admin
from django.http import HttpRequest
from django.utils.html import format_html

from menu.models import Category, Dish, Restaurant


class DishInline(admin.TabularInline):
    model = Dish
    fields = ["name", "price", "position"]
    extra = 0


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "position"]
    list_editable = ["position"]
    inlines = [DishInline]


@admin.register(Dish)
class DishAdmin(admin.ModelAdmin):
    list_display = ["thumbnail", "name", "category", "price", "position"]
    list_display_links = ["thumbnail", "name"]
    list_editable = ["price", "position"]
    list_filter = ["category"]
    search_fields = ["name", "description"]
    list_select_related = ["category"]
    readonly_fields = ["thumbnail"]

    @admin.display(description="Preview")
    def thumbnail(self, dish: Dish) -> str:
        if not dish.photo:
            return "-"
        return format_html('<img src="{}" alt="" width="80">', dish.photo.url)


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ["name", "address", "phone"]

    def has_add_permission(self, request: HttpRequest) -> bool:
        # One restaurant only: the "Add" button disappears once it exists.
        return not Restaurant.objects.exists()

    def has_delete_permission(
        self, request: HttpRequest, obj: Restaurant | None = None
    ) -> bool:
        # The menu page needs it, so nobody may delete it.
        return False
