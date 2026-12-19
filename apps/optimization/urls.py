
"""apps/optimization/urls.py"""
from django.urls import path

from .views import RouteFuelOptimizationView

urlpatterns = [
    path("optimize-fuel/", RouteFuelOptimizationView.as_view(), name="optimize-fuel"),
]
