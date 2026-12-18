
"""
Shared pytest fixtures.

Kept intentionally minimal at scaffold time. Factory Boy factories
and service-level fixtures are added per-app as each app's tests
are implemented (Phase 7).
"""
import pytest


@pytest.fixture
def api_client():
    from rest_framework.test import APIClient

    return APIClient()
