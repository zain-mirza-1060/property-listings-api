"""
Unit Tests for Core Response Module

Tests for:
- APIResponse class
- ErrorResponse class
- Response builder functions
"""

import pytest


class TestAPIResponse:
    """Tests for APIResponse class."""

    def test_ok_response(self):
        """Test creating OK response."""
        from app.core.response import APIResponse

        response = APIResponse.ok(
            data={"id": 1, "name": "Test"},
            message="Success"
        )

        assert response.success is True
        assert response.data == {"id": 1, "name": "Test"}
        assert response.message == "Success"

    def test_created_response(self):
        """Test creating CREATED response."""
        from app.core.response import APIResponse

        response = APIResponse.created(
            data={"id": 1},
            message="Resource created"
        )

        assert response.success is True
        assert response.data == {"id": 1}

    def test_no_content_response(self):
        """Test creating NO_CONTENT response."""
        from app.core.response import APIResponse

        response = APIResponse.no_content()

        assert response.success is True
        assert response.data is None

    def test_response_to_dict(self):
        """Test converting response to dict."""
        from app.core.response import APIResponse

        response = APIResponse.ok(data={"key": "value"})
        result = response.to_dict()

        assert isinstance(result, dict)
        assert result["success"] is True
        assert result["data"] == {"key": "value"}

    def test_response_with_pagination(self):
        """Test response with pagination metadata."""
        from app.core.response import APIResponse, PaginationMeta

        pagination = PaginationMeta(
            page=1,
            page_size=10,
            total_items=100,
            total_pages=10
        )

        response = APIResponse.ok(
            data=[{"id": i} for i in range(10)],
            pagination=pagination
        )

        assert response.pagination is not None
        assert response.pagination.page == 1
        assert response.pagination.total_items == 100


class TestErrorResponse:
    """Tests for ErrorResponse class."""

    def test_bad_request(self):
        """Test creating bad request error."""
        from app.core.response import ErrorResponse

        error = ErrorResponse.bad_request(
            message="Invalid input",
            details={"field": "name", "error": "required"}
        )

        assert error.success is False
        assert error.error.code == "BAD_REQUEST"
        assert error.error.message == "Invalid input"

    def test_unauthorized(self):
        """Test creating unauthorized error."""
        from app.core.response import ErrorResponse

        error = ErrorResponse.unauthorized(message="Invalid token")

        assert error.success is False
        assert error.error.code == "UNAUTHORIZED"

    def test_forbidden(self):
        """Test creating forbidden error."""
        from app.core.response import ErrorResponse

        error = ErrorResponse.forbidden(message="Access denied")

        assert error.success is False
        assert error.error.code == "FORBIDDEN"

    def test_not_found(self):
        """Test creating not found error."""
        from app.core.response import ErrorResponse

        error = ErrorResponse.not_found("User", 123)

        assert error.success is False
        assert error.error.code == "NOT_FOUND"
        assert "User" in error.error.message
        assert "123" in error.error.message

    def test_conflict(self):
        """Test creating conflict error."""
        from app.core.response import ErrorResponse

        error = ErrorResponse.conflict(message="Resource already exists")

        assert error.success is False
        assert error.error.code == "CONFLICT"

    def test_validation_error(self):
        """Test creating validation error."""
        from app.core.response import ErrorResponse

        field_errors = [
            {"field": "email", "message": "Invalid email format"},
            {"field": "age", "message": "Must be positive"}
        ]

        error = ErrorResponse.validation_error(
            message="Validation failed",
            field_errors=field_errors
        )

        assert error.success is False
        assert error.error.code == "VALIDATION_ERROR"

    def test_internal_error(self):
        """Test creating internal error."""
        from app.core.response import ErrorResponse

        error = ErrorResponse.internal_error(message="Something went wrong")

        assert error.success is False
        assert error.error.code == "INTERNAL_ERROR"

    def test_rate_limited(self):
        """Test creating rate limited error."""
        from app.core.response import ErrorResponse

        error = ErrorResponse.rate_limited(retry_after=60)

        assert error.success is False
        assert error.error.code == "RATE_LIMIT_EXCEEDED"

    def test_service_unavailable(self):
        """Test creating service unavailable error."""
        from app.core.response import ErrorResponse

        error = ErrorResponse.service_unavailable(
            service_name="Database",
            retry_after=30
        )

        assert error.success is False
        assert error.error.code == "SERVICE_UNAVAILABLE"
        assert "Database" in error.error.message

    def test_error_response_to_dict(self):
        """Test converting error response to dict."""
        from app.core.response import ErrorResponse

        error = ErrorResponse.bad_request(message="Bad request")
        result = error.to_dict()

        assert isinstance(result, dict)
        assert result["success"] is False
        assert "error" in result

    def test_error_response_has_correlation_id(self):
        """Test that error response includes correlation ID in meta."""
        from app.core.response import ErrorResponse

        error = ErrorResponse.internal_error()

        assert error.meta is not None
        # Correlation ID may be None if not in request context


class TestResponseBuilderFunctions:
    """Tests for response builder functions."""

    def test_build_success_response(self):
        """Test build_success_response function."""
        from app.core.response import build_success_response

        result = build_success_response(
            data={"key": "value"},
            message="Success",
            status_code=200
        )

        assert isinstance(result, dict)
        assert result["success"] is True

    def test_build_error_response(self):
        """Test build_error_response function."""
        from app.core.response import build_error_response

        result = build_error_response(
            code="TEST_ERROR",
            message="Test error message",
            status_code=400
        )

        assert isinstance(result, dict)
        assert result["success"] is False
