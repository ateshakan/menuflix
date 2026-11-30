from django.contrib import admin
from django.urls import path

from config import views

# The titles of the admin pages. Set before `urlpatterns`, like everything that
# changes `admin.site`.
admin.site.site_header = "Menuflix admin"
admin.site.site_title = "Menuflix admin"
admin.site.index_title = "Manage the menu"

urlpatterns = [
    path("", views.home, name="home"),
    path("admin/", admin.site.urls),
]
