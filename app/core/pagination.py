"""Reusable pagination helpers used by all list endpoints.

PaginationParams / PagedResult are plain dataclasses (internal helpers, not API
boundary models). get_pagination is a FastAPI dependency that reads page and
page_size from query params. Offset-based pagination for now; cursor-based is
the production upgrade for very large tables.
"""

import math
from dataclasses import dataclass
from typing import Generic, TypeVar

from fastapi import Query

from app.core.constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE

T = TypeVar("T")


@dataclass
class PaginationParams:
    page: int = 1
    page_size: int = 20

    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    def limit(self) -> int:
        return self.page_size


@dataclass
class PagedResult(Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int

    def total_pages(self) -> int:
        if self.total == 0:
            return 0
        return math.ceil(self.total / self.page_size)

    def has_next(self) -> bool:
        return self.page < self.total_pages()

    def has_previous(self) -> bool:
        return self.page > 1


def get_pagination(
    page: int = Query(
        default=1,
        ge=1,
        description="Page number starting from 1",
    ),
    page_size: int = Query(
        default=DEFAULT_PAGE_SIZE,
        ge=1,
        le=MAX_PAGE_SIZE,
        description="Number of items per page",
    ),
) -> PaginationParams:
    return PaginationParams(page=page, page_size=page_size)


def paginate(
    items: list[T], total: int, params: PaginationParams
) -> PagedResult[T]:
    return PagedResult(
        items=items,
        total=total,
        page=params.page,
        page_size=params.page_size,
    )
