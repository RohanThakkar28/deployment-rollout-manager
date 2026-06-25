"""Shared response shapes used across all endpoints.

PaginatedResponse and APIResponse are the consistent envelopes every API
response is wrapped in, so clients always know where to find the data and the
pagination metadata.
"""

from typing import Generic, TypeVar

from pydantic import BaseModel

from app.core.pagination import PagedResult

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_previous: bool

    @classmethod
    def from_paged_result(
        cls, result: PagedResult, item_schema: type[T]
    ) -> "PaginatedResponse[T]":
        return cls(
            items=[
                item_schema.model_validate(item, from_attributes=True)
                for item in result.items
            ],
            total=result.total,
            page=result.page,
            page_size=result.page_size,
            total_pages=result.total_pages(),
            has_next=result.has_next(),
            has_previous=result.has_previous(),
        )


class APIResponse(BaseModel, Generic[T]):
    success: bool = True
    data: T | None = None
    message: str | None = None

    @classmethod
    def ok(
        cls, data: T, message: str | None = None
    ) -> "APIResponse[T]":
        return cls(success=True, data=data, message=message)

    @classmethod
    def created(
        cls, data: T, message: str | None = None
    ) -> "APIResponse[T]":
        return cls(success=True, data=data, message=message)


class SuccessResponse(BaseModel):
    success: bool = True
    message: str


class HealthResponse(BaseModel):
    status: str
    environment: str
    version: str
    db: str | None = None
