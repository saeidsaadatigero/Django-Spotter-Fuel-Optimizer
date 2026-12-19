
"""
Project-wide DRF exception handling.

Converts every exception into the standard response envelope:
    {"status": "error", "data": None, "message": <str>, "errors": <dict|list|str>}

Service-layer code should raise descriptive exceptions (never return
None to signal failure). Domain-specific exception subclasses belong
in each app's own exceptions.py (e.g. apps/fuel/exceptions.py),
created during the corresponding implementation phase.
"""
from __future__ import annotations

import logging

from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger(__name__)


class ServiceException(Exception):
    """Base class for all service-layer exceptions in the project."""

    default_message = "A service error occurred."

    def __init__(self, message: str | None = None, *, errors=None) -> None:
        self.message = message or self.default_message
        self.errors = errors
        super().__init__(self.message)


def custom_exception_handler(exc, context):
    """
    Wraps DRF's default exception handler so every error response
    follows {status, data, message, errors}, and internal tracebacks
    are never leaked to the client.
    """
    response = drf_exception_handler(exc, context)

    if response is not None:
        errors = response.data
        message = (
            errors.get("detail")
            if isinstance(errors, dict) and "detail" in errors
            else "Request failed validation."
        )
        response.data = {
            "status": "error",
            "data": None,
            "message": str(message),
            "errors": errors,
        }
        return response

    if isinstance(exc, ServiceException):
        logger.warning("service_exception", extra={"service_message": exc.message})
        return Response(
            {
                "status": "error",
                "data": None,
                "message": exc.message,
                "errors": exc.errors,
            },
            status=400,
        )

    # Unhandled exception: log the real error server-side, never leak
    # the traceback or exception type to the client.
    logger.exception("unhandled_exception")
    return Response(
        {
            "status": "error",
            "data": None,
            "message": "An unexpected error occurred.",
            "errors": None,
        },
        status=500,
    )
