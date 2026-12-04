from django.urls import path

from menu import views

urlpatterns = [
    path("", views.menu, name="home"),
    path("dishes/<int:pk>/", views.dish_detail, name="dish_detail"),
    path("table-card/", views.table_card, name="table_card"),
]
