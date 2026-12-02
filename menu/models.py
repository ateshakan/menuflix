from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse


class Category(models.Model):
    name = models.CharField(max_length=50, unique=True)
    position = models.PositiveSmallIntegerField(
        default=0, help_text="Smaller numbers come first on the menu."
    )

    class Meta:
        ordering = ["position", "name"]
        verbose_name_plural = "categories"

    def __str__(self) -> str:
        return self.name


class Dish(models.Model):
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="dishes"
    )
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    price = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="In euros, for example 12.50.",
    )
    position = models.PositiveSmallIntegerField(
        default=0, help_text="Smaller numbers come first in the category."
    )
    photo = models.ImageField(upload_to="dishes/", blank=True)
    is_available = models.BooleanField(
        "available", default=True, help_text="Untick it when the kitchen runs out."
    )

    class Meta:
        ordering = ["position", "name"]
        verbose_name_plural = "dishes"

    def __str__(self) -> str:
        return self.name

    def get_absolute_url(self) -> str:
        return reverse("dish_detail", args=[self.pk])


class Restaurant(models.Model):
    name = models.CharField(max_length=100)
    tagline = models.CharField(
        max_length=150, blank=True, help_text="For example: Wood-fired pizza since 1987"
    )
    address = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    opening_hours = models.TextField(blank=True, help_text="As guests should read it,")

    def __str__(self) -> str:
        return self.name
