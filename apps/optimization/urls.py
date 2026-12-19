
"""apps/optimization/urls.py"""
from django.urls import path

from .views import RouteFuelOptimizationView, route_map

urlpatterns = [
    path("maps/<uuid:map_id>/", route_map, name="route-map"),
    path("optimize-fuel/", RouteFuelOptimizationView.as_view(), name="optimize-fuel"),
]
