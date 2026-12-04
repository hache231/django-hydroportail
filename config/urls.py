from django.contrib import admin
from django.urls import include, path

from apps.geoportal.api import api

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", api.urls),
    path("", include("apps.core.urls")),
    path("comptes/", include("apps.accounts.urls")),
    path("carte/", include("apps.geoportal.urls")),
]
