
"""
Root URL configuration.

NOT YET FULLY IMPLEMENTED -- app-level urls.py files are wired here
in Phase 6 (API). Only health-check and schema endpoints are real.
"""
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from rest_framework.decorators import api_view
from rest_framework.response import Response

API_PREFIX = "api/v1/"


@api_view(["GET"])
def health_check(request):
    return Response({"status": "ok", "data": {"service": "spotter"}, "message": "healthy", "errors": None})


urlpatterns = [
    path("admin/", admin.site.urls),
    path(f"{API_PREFIX}health/", health_check, name="health-check"),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    # path(f"{API_PREFIX}routes/", include("apps.routing.urls")),
    # path(f"{API_PREFIX}fuel-stations/", include("apps.fuel.urls")),
]
