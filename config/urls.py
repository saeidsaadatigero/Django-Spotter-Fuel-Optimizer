
"""config/urls.py"""
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.utils import extend_schema
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView
from rest_framework.decorators import api_view
from rest_framework.response import Response

API_PREFIX = "api/v1/"


@extend_schema(responses={200: dict})
@api_view(["GET"])
def health_check(request):
    return Response({"status": "ok", "data": {"service": "spotter"}, "message": "healthy", "errors": None})


urlpatterns = [
    path("admin/", admin.site.urls),
    path(f"{API_PREFIX}health/", health_check, name="health-check"),
    path(f"{API_PREFIX}routes/", include("apps.optimization.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]
