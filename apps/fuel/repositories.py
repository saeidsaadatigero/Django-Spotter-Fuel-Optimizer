
"""
Repository pattern base class.

Services receive a repository instance through constructor injection
(dependency injection), never import the ORM directly. This allows
repositories to be swapped (e.g. Django ORM vs. a future MongoDB
implementation) and mocked in service unit tests.

Concrete repositories (e.g. FuelStationRepository, FuelPriceRepository)
are implemented in Phase 3 (Data Pipeline) and will subclass
BaseRepository below.
"""
from __future__ import annotations

import abc
from typing import Any, Generic, TypeVar

T = TypeVar("T")


class BaseRepository(abc.ABC, Generic[T]):
    """Abstract contract every concrete repository must implement."""

    @abc.abstractmethod
    def get_by_id(self, pk: Any) -> T | None:
        raise NotImplementedError

    @abc.abstractmethod
    def list(self, **filters: Any) -> list[T]:
        raise NotImplementedError

    @abc.abstractmethod
    def create(self, **fields: Any) -> T:
        raise NotImplementedError

    @abc.abstractmethod
    def bulk_create(self, items: list[dict[str, Any]]) -> list[T]:
        raise NotImplementedError
