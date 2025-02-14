"""Standardized Response Builder Module.

Features:
- Consistent API response structure
- Success and error response builders
- Pagination support
- Response metadata handling
- Serialization helpers
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field

from .logging import get_correlation_id, mask_sensitive_data


class PaginationMeta(BaseModel):
    """Pagination metadata for list responses."""

    page: int = Field(..., description="Current page number (1-indexed)")
    page_size: int = Field(..., description="Number of items per page")
    total_items: int = Field(..., description="Total number of items")
    total_pages: int = Field(..., description="Total number of pages")
    has_next: bool = Field(..., description="Whether there is a next page")
    has_previous: bool = Field(..., description="Whether there is a previous page")

    @classmethod
    def create(cls, page: int, page_size: int, total_items: int) -> "PaginationMeta":
        """Create pagination metadata from parameters."""
        total_pages = (total_items + page_size - 1) // page_size if page_size > 0 else 0
        return cls(
            page=page,
            page_size=page_size,
            total_items=total_items,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1,
        )


class ResponseMeta(BaseModel):
    """Response metadata."""

    correlation_id: Optional[str] = Field(None, description="Request correlation ID")
    timestamp: str = Field(..., description="Response timestamp in ISO format")
    duration_ms: Optional[float] = Field(
        None, description="Request processing duration in milliseconds"
    )
    version: str = Field(default="1.0", description="API version")


class APIResponse(BaseModel):
    """Standardized API response structure.

    Usage:
        # Success response with data
        return APIResponse.ok(data={"user_id": 123})

        # Success response with message
        return APIResponse.ok(message="User created successfully")

        # Paginated response
        return APIResponse.paginated(items=users, page=1, page_size=10, total=100)
    """

    success: bool = Field(
        default=True, description="Whether the request was successful"
    )
    message: Optional[str] = Field(None, description="Response message")
    data: Optional[Any] = Field(None, description="Response data")
    meta: Optional[ResponseMeta] = Field(None, description="Response metadata")
    pagination: Optional[PaginationMeta] = Field(
        None, description="Pagination info for list responses"
    )

    model_config = {"arbitrary_types_allowed": True}

    @classmethod
    def ok(
        cls,
        data: Any = None,
        message: Optional[str] = None,
        meta: Optional[Dict[str, Any]] = None,
        duration_ms: Optional[float] = None,
    ) -> "APIResponse":
        """Create a successful response.

        Args:
            data: Response data
            message: Optional success message
            meta: Additional metadata
            duration_ms: Request processing duration

        Returns:
            APIResponse instance
        """
        response_meta = ResponseMeta(
            correlation_id=get_correlation_id(),
            timestamp=datetime.now(timezone.utc).isoformat(),
            duration_ms=duration_ms,
        )

        return cls(
            success=True,
            message=message,
            data=data,
            meta=response_meta,
        )

    @classmethod
    def created(
        cls,
        data: Any = None,
        message: str = "Resource created successfully",
        resource_id: Optional[Union[str, int]] = None,
    ) -> "APIResponse":
        """Create a response for successful resource creation."""
        if resource_id is not None and isinstance(data, dict):
            data["id"] = resource_id
        elif resource_id is not None:
            data = {"id": resource_id}

        return cls.ok(data=data, message=message)

    @classmethod
    def updated(
        cls,
        data: Any = None,
        message: str = "Resource updated successfully",
    ) -> "APIResponse":
        """Create a response for successful resource update."""
        return cls.ok(data=data, message=message)

    @classmethod
    def deleted(
        cls,
        message: str = "Resource deleted successfully",
        resource_id: Optional[Union[str, int]] = None,
    ) -> "APIResponse":
        """Create a response for successful resource deletion."""
        data = {"id": resource_id} if resource_id is not None else None
        return cls.ok(data=data, message=message)

    @classmethod
    def paginated(
        cls,
        items: List[Any],
        page: int,
        page_size: int,
        total_items: int,
        message: Optional[str] = None,
    ) -> "APIResponse":
        """Create a paginated list response.

        Args:
            items: List of items for current page
            page: Current page number (1-indexed)
            page_size: Number of items per page
            total_items: Total number of items across all pages
            message: Optional message

        Returns:
            APIResponse with pagination metadata
        """
        response_meta = ResponseMeta(
            correlation_id=get_correlation_id(),
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

        pagination = PaginationMeta.create(page, page_size, total_items)

        return cls(
            success=True,
            message=message,
            data=items,
            meta=response_meta,
            pagination=pagination,
        )

    @classmethod
    def no_content(cls, message: str = "No content") -> "APIResponse":
        """Create a no content response."""
        return cls.ok(data=None, message=message)

    def to_dict(self) -> Dict[str, Any]:
        """Convert response to dictionary."""
        result = {
            "success": self.success,
        }

        if self.message:
            result["message"] = self.message

        if self.data is not None:
            result["data"] = self.data

        if self.meta:
            result["meta"] = self.meta.model_dump(exclude_none=True)

        if self.pagination:
            result["pagination"] = self.pagination.model_dump()

        return result


class ErrorDetail(BaseModel):
    """Error detail structure."""

    code: str = Field(..., description="Error code")
    message: str = Field(..., description="Error message")
    field: Optional[str] = Field(None, description="Field name for validation errors")
    details: Optional[Dict[str, Any]] = Field(
        None, description="Additional error details"
    )


class ErrorResponse(BaseModel):
    """Standardized error response structure.

    Usage:
        # Simple error
        return ErrorResponse.create(
            code="VALIDATION_ERROR",
            message="Invalid input",
            status_code=400
        )

        # Error with field errors
        return ErrorResponse.validation_error(field_errors=[
            {"field": "email", "message": "Invalid email format"}
        ])
    """

    success: bool = Field(default=False, description="Always False for errors")
    error: ErrorDetail = Field(..., description="Error details")
    meta: ResponseMeta = Field(..., description="Response metadata")

    @classmethod
    def create(
        cls,
        code: str,
        message: str,
        details: Optional[Dict[str, Any]] = None,
        field: Optional[str] = None,
    ) -> "ErrorResponse":
        """Create an error response.

        Args:
            code: Error code
            message: Error message
            details: Additional error details
            field: Field name for validation errors

        Returns:
            ErrorResponse instance
        """
        # Mask sensitive data in details
        if details:
            details = mask_sensitive_data(details)
        error = ErrorDetail(
            code=code,
            message=message,
            field=field,
            details=details,
        )

        meta = ResponseMeta(
            correlation_id=get_correlation_id(),
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

        return cls(success=False, error=error, meta=meta)

    @classmethod
    def validation_error(
        cls,
        message: str = "Validation failed",
        field_errors: Optional[List[Dict[str, Any]]] = None,
    ) -> "ErrorResponse":
        """Create a validation error response."""
        return cls.create(
            code="VALIDATION_ERROR",
            message=message,
            details={"field_errors": field_errors} if field_errors else None,
        )

    @classmethod
    def not_found(
        cls,
        resource_type: str = "Resource",
        resource_id: Optional[Union[str, int]] = None,
    ) -> "ErrorResponse":
        """Create a not found error response."""
        message = f"{resource_type} not found"
        if resource_id is not None:
            message = f"{resource_type} with ID {resource_id} not found"

        return cls.create(
            code="NOT_FOUND",
            message=message,
            details=(
                {
                    "resource_type": resource_type,
                    "resource_id": resource_id,
                }
                if resource_id
                else None
            ),
        )

    @classmethod
    def unauthorized(
        cls,
        message: str = "Authentication required",
    ) -> "ErrorResponse":
        """Create an unauthorized error response."""
        return cls.create(code="UNAUTHORIZED", message=message)

    @classmethod
    def forbidden(
        cls,
        message: str = "Permission denied",
    ) -> "ErrorResponse":
        """Create a forbidden error response."""
        return cls.create(code="FORBIDDEN", message=message)

    @classmethod
    def internal_error(
        cls,
        message: str = "An internal error occurred",
        details: Optional[Dict[str, Any]] = None,
    ) -> "ErrorResponse":
        """Create an internal server error response."""
        return cls.create(
            code="INTERNAL_ERROR",
            message=message,
            details=details,
        )

    @classmethod
    def rate_limited(
        cls,
        retry_after: Optional[int] = None,
    ) -> "ErrorResponse":
        """Create a rate limit error response."""
        return cls.create(
            code="RATE_LIMIT_EXCEEDED",
            message="Rate limit exceeded. Please try again later.",
            details={"retry_after_seconds": retry_after} if retry_after else None,
        )

    @classmethod
    def conflict(
        cls,
        message: str = "Resource conflict",
        details: Optional[Dict[str, Any]] = None,
    ) -> "ErrorResponse":
        """Create a conflict error response."""
        return cls.create(
            code="CONFLICT",
            message=message,
            details=details,
        )

    @classmethod
    def service_unavailable(
        cls,
        service_name: Optional[str] = None,
        retry_after: Optional[int] = None,
    ) -> "ErrorResponse":
        """Create a service unavailable error response."""
        message = "Service temporarily unavailable"
        if service_name:
            message = f"{service_name} is temporarily unavailable"

        return cls.create(
            code="SERVICE_UNAVAILABLE",
            message=message,
            details={"retry_after_seconds": retry_after} if retry_after else None,
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert error response to dictionary."""
        return {
            "success": self.success,
            "error": self.error.model_dump(exclude_none=True),
            "meta": self.meta.model_dump(exclude_none=True),
        }


# Response Builder Functions


def build_success_response(
    data: Any = None,
    message: Optional[str] = None,
    status_code: int = 200,
) -> Dict[str, Any]:
    """Build a success response dictionary.

    Args:
        data: Response data
        message: Optional message
        status_code: HTTP status code

    Returns:
        Response dictionary
    """
    return APIResponse.ok(data=data, message=message).to_dict()


def build_error_response(
    code: str,
    message: str,
    status_code: int = 500,
    details: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Build an error response dictionary.

    Args:
        code: Error code
        message: Error message
        status_code: HTTP status code
        details: Additional details

    Returns:
        Response dictionary
    """
    return ErrorResponse.create(code=code, message=message, details=details).to_dict()


def build_list_response(
    items: List[Any],
    page: int = 1,
    page_size: int = 20,
    total_items: Optional[int] = None,
) -> Dict[str, Any]:
    """Build a paginated list response dictionary.

    Args:
        items: List of items
        page: Current page (1-indexed)
        page_size: Items per page
        total_items: Total items (defaults to len(items) if not provided)

    Returns:
        Response dictionary with pagination
    """
    if total_items is None:
        total_items = len(items)
    return APIResponse.paginated(
        items=items,
        page=page,
        page_size=page_size,
        total_items=total_items,
    ).to_dict()


# Legacy Response Format Support


class LegacyResponse:
    """Helper for building responses in legacy format.

    Maintains backward compatibility with existing API consumers.
    """

    @staticmethod
    def success(
        message: str,
        data: Any = None,
        status_code: int = 200,
    ) -> Dict[str, Any]:
        """Build legacy success response."""
        return {
            "statusCode": status_code,
            "message": message,
            "data": data or {},
        }

    @staticmethod
    def error(
        message: str,
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Build legacy error response."""
        response = {
            "statusCode": status_code,
            "message": message,
        }
        if details:
            response["details"] = details
        return response

    @staticmethod
    def from_api_response(response: APIResponse) -> Dict[str, Any]:
        """Convert APIResponse to legacy format."""
        return {
            "statusCode": 200 if response.success else 500,
            "message": response.message or ("Success" if response.success else "Error"),
            "data": response.data or {},
        }

    @staticmethod
    def from_error_response(
        response: ErrorResponse, status_code: int = 500
    ) -> Dict[str, Any]:
        """Convert ErrorResponse to legacy format."""
        return {
            "statusCode": status_code,
            "message": response.error.message,
            "details": response.error.details,
        }
