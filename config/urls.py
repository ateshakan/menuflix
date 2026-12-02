from django.conf import settings
from django.conf.urls.static import static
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


# Serve the uploaded photos from MEDIA_ROOT. static() does it only while DEBUG is on:
# it is for your laptop, not for a real server.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
