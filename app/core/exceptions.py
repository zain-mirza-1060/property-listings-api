"""Centralized Error Handling Module.

Features:
- Custom domain-specific exceptions
- Standardized error response format
- Stack trace logging and sanitization
- Graylog/monitoring integration support
- HTTP status code mapping
"""
import os

import traceback
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Type, Union

from .logging import get_correlation_id, get_logger, mask_sensitive_data

logger = get_logger(__name__)


class ErrorCode(str, Enum):
    """Standardized error codes for API responses."""

    # Validation Errors (4xx)
    VALIDATION_ERROR = "VALIDATION_ERROR"
    INVALID_INPUT = "INVALID_INPUT"
    MISSING_REQUIRED_FIELD = "MISSING_REQUIRED_FIELD"
    INVALID_FORMAT = "INVALID_FORMAT"
    INVALID_RANGE = "INVALID_RANGE"
    INVALID_TYPE = "INVALID_TYPE"

    # Authentication/Authorization Errors (4xx)
    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"
    INVALID_TOKEN = os.environ.get("INVALID_TOKEN", "")
    TOKEN_EXPIRED = "TOKEN_EXPIRED"
    INSUFFICIENT_PERMISSIONS = "INSUFFICIENT_PERMISSIONS"

    # Resource Errors (4xx)
    NOT_FOUND = "NOT_FOUND"
    RESOURCE_NOT_FOUND = "RESOURCE_NOT_FOUND"
    ALREADY_EXISTS = "ALREADY_EXISTS"
    CONFLICT = "CONFLICT"

    # Rate Limiting (4xx)
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    TOO_MANY_REQUESTS = "TOO_MANY_REQUESTS"

    # Server Errors (5xx)
    INTERNAL_ERROR = "INTERNAL_ERROR"
    DATABASE_ERROR = "DATABASE_ERROR"
    EXTERNAL_SERVICE_ERROR = "EXTERNAL_SERVICE_ERROR"
    CONFIGURATION_ERROR = "CONFIGURATION_ERROR"
    SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"
    TIMEOUT = "TIMEOUT"


class BaseAPIException(Exception):
    """Base exception class for all API exceptions.

    Provides:
    - Standardized error structure
    - HTTP status code mapping
    - Correlation ID tracking
    - Logging integration
    - Serialization to JSON response
    """

    status_code: int = 500
    error_code: ErrorCode = ErrorCode.INTERNAL_ERROR
    default_message: str = "An unexpected error occurred"

    def __init__(
        self,
        message: Optional[str] = None,
        error_code: Optional[ErrorCode] = None,
        status_code: Optional[int] = None,
        details: Optional[Dict[str, Any]] = None,
        field_errors: Optional[List[Dict[str, Any]]] = None,
        original_exception: Optional[Exception] = None,
        log_error: bool = True,
    ):
        self.message = message or self.default_message
        self.error_code = error_code or self.__class__.error_code
        self.status_code = status_code or self.__class__.status_code
        self.details = details or {}
        self.field_errors = field_errors or []
        self.original_exception = original_exception
        self.correlation_id = get_correlation_id()
        self.timestamp = datetime.now(timezone.utc).isoformat()

        super().__init__(self.message)

        if log_error:
            self._log_error()

    def _log_error(self):
        """Log error with appropriate level and context."""
        log_data = {
            "event": "api_exception",
            "error_code": self.error_code.value,
            "status_code": self.status_code,
            "correlation_id": self.correlation_id,
            "details": mask_sensitive_data(self.details),
        }

        if self.field_errors:
            log_data["field_errors"] = self.field_errors

        if self.status_code >= 500:
            # Server errors - log as error with stack trace
            if self.original_exception:
                logger.error(
                    f"Server error: {self.message}",
                    exc_info=self.original_exception,
                    **log_data,
                )
            else:
                logger.error(f"Server error: {self.message}", **log_data)
        elif self.status_code >= 400:
            # Client errors - log as warning
            logger.warning(f"Client error: {self.message}", **log_data)
        else:
            # Other errors - log as info
            logger.info(f"Exception: {self.message}", **log_data)

    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to API response dictionary."""
        response = {
            "success": False,
            "error": {
                "code": self.error_code.value,
                "message": self.message,
                "timestamp": self.timestamp,
                "correlation_id": self.correlation_id,
            },
        }

        if self.details:
            response["error"]["details"] = mask_sensitive_data(self.details)

        if self.field_errors:
            response["error"]["field_errors"] = self.field_errors

        return response

    def get_sanitized_stack_trace(self) -> Optional[str]:
        """Get sanitized stack trace (removes sensitive paths/info)."""
        if self.original_exception:
            stack = traceback.format_exception(
                type(self.original_exception),
                self.original_exception,
                self.original_exception.__traceback__,
            )
            # Sanitize stack trace - remove full file paths
            sanitized = []
            for line in stack:
                # Replace full paths with relative paths
                if 'File "' in line:
                    # Keep only the filename and relevant path parts
                    parts = line.split('"')
                    if len(parts) >= 2:
                        path = parts[1]
                        # Extract just app-related path
                        if "/app/" in path:
                            path = path[path.index("/app/"):]
                        parts[1] = path
                        line = '"'.join(parts)
                sanitized.append(line)
            return "".join(sanitized)
        return None


class ValidationError(BaseAPIException):
    """Raised when input validation fails."""

    status_code = 422
    error_code = ErrorCode.VALIDATION_ERROR
    default_message = "Validation failed"

    def __init__(
        self,
        message: Optional[str] = None,
        field: Optional[str] = None,
        value: Any = None,
        constraints: Optional[Dict[str, Any]] = None,
        field_errors: Optional[List[Dict[str, Any]]] = None,
        **kwargs,
    ):
        details = {}
        if field:
            details["field"] = field
        if value is not None:
            details["provided_value"] = mask_sensitive_data(value)
        if constraints:
            details["constraints"] = constraints

        # Build field_errors if single field error provided
        if field and not field_errors:
            field_errors = [
                {
                    "field": field,
                    "message": message or "Invalid value",
                    "code": ErrorCode.INVALID_INPUT.value,
                }
            ]

        super().__init__(
            message=message, details=details, field_errors=field_errors, **kwargs
        )


class NotFoundError(BaseAPIException):
    """Raised when a requested resource is not found."""

    status_code = 404
    error_code = ErrorCode.NOT_FOUND
    default_message = "Resource not found"

    def __init__(
        self,
        message: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[Union[str, int]] = None,
        **kwargs,
    ):
        details = {}
        if resource_type:
            details["resource_type"] = resource_type
        if resource_id is not None:
            details["resource_id"] = resource_id

        if not message and resource_type and resource_id is not None:
            message = f"{resource_type} with ID {resource_id} not found"

        super().__init__(message=message, details=details, **kwargs)


class PermissionDeniedError(BaseAPIException):
    """Raised when user lacks permission for an action."""

    status_code = 403
    error_code = ErrorCode.FORBIDDEN
    default_message = "Permission denied"

    def __init__(
        self,
        message: Optional[str] = None,
        required_permission: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[Union[str, int]] = None,
        **kwargs,
    ):
        details = {}
        if required_permission:
            details["required_permission"] = required_permission
        if resource_type:
            details["resource_type"] = resource_type
        if resource_id is not None:
            details["resource_id"] = resource_id

        super().__init__(message=message, details=details, **kwargs)


class UnauthorizedError(BaseAPIException):
    """Raised when authentication is required or failed."""

    status_code = 401
    error_code = ErrorCode.UNAUTHORIZED
    default_message = "Authentication required"


class DatabaseError(BaseAPIException):
    """Raised when database operations fail."""

    status_code = 500
    error_code = ErrorCode.DATABASE_ERROR
    default_message = "Database operation failed"

    def __init__(
        self,
        message: Optional[str] = None,
        operation: Optional[str] = None,
        table: Optional[str] = None,
        original_exception: Optional[Exception] = None,
        **kwargs,
    ):
        details = {}
        if operation:
            details["operation"] = operation
        if table:
            details["table"] = table

        super().__init__(
            message=message,
            details=details,
            original_exception=original_exception,
            **kwargs,
        )


class ExternalServiceError(BaseAPIException):
    """Raised when external service calls fail."""

    status_code = 502
    error_code = ErrorCode.EXTERNAL_SERVICE_ERROR
    default_message = "External service error"

    def __init__(
        self,
        message: Optional[str] = None,
        service_name: Optional[str] = None,
        operation: Optional[str] = None,
        response_code: Optional[int] = None,
        original_exception: Optional[Exception] = None,
        **kwargs,
    ):
        details = {}
        if service_name:
            details["service"] = service_name
        if operation:
            details["operation"] = operation
        if response_code is not None:
            details["response_code"] = response_code

        super().__init__(
            message=message,
            details=details,
            original_exception=original_exception,
            **kwargs,
        )


class ConfigurationError(BaseAPIException):
    """Raised when configuration is invalid or missing."""

    status_code = 500
    error_code = ErrorCode.CONFIGURATION_ERROR
    default_message = "Configuration error"

    def __init__(
        self,
        message: Optional[str] = None,
        config_key: Optional[str] = None,
        expected_type: Optional[str] = None,
        **kwargs,
    ):
        details = {}
        if config_key:
            details["config_key"] = config_key
        if expected_type:
            details["expected_type"] = expected_type

        super().__init__(message=message, details=details, **kwargs)


class RateLimitError(BaseAPIException):
    """Raised when rate limit is exceeded."""

    status_code = 429
    error_code = ErrorCode.RATE_LIMIT_EXCEEDED
    default_message = "Rate limit exceeded"

    def __init__(
        self,
        message: Optional[str] = None,
        retry_after: Optional[int] = None,
        limit: Optional[int] = None,
        window_seconds: Optional[int] = None,
        **kwargs,
    ):
        details = {}
        if retry_after is not None:
            details["retry_after_seconds"] = retry_after
        if limit is not None:
            details["limit"] = limit
        if window_seconds is not None:
            details["window_seconds"] = window_seconds

        super().__init__(message=message, details=details, **kwargs)


class ConflictError(BaseAPIException):
    """Raised when there's a resource conflict."""

    status_code = 409
    error_code = ErrorCode.CONFLICT
    default_message = "Resource conflict"

    def __init__(
        self,
        message: Optional[str] = None,
        resource_type: Optional[str] = None,
        conflict_field: Optional[str] = None,
        **kwargs,
    ):
        details = {}
        if resource_type:
            details["resource_type"] = resource_type
        if conflict_field:
            details["conflict_field"] = conflict_field

        super().__init__(message=message, details=details, **kwargs)


class TimeoutError(BaseAPIException):
    """Raised when an operation times out."""

    status_code = 504
    error_code = ErrorCode.TIMEOUT
    default_message = "Operation timed out"

    def __init__(
        self,
        message: Optional[str] = None,
        operation: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        **kwargs,
    ):
        details = {}
        if operation:
            details["operation"] = operation
        if timeout_seconds is not None:
            details["timeout_seconds"] = timeout_seconds

        super().__init__(message=message, details=details, **kwargs)


# Exception handler
_exception_handlers: Dict[Type[Exception], Type[BaseAPIException]] = {
    ValueError: ValidationError,
    KeyError: NotFoundError,
    PermissionError: PermissionDeniedError,
}


def register_exception_handler(
    exception_type: Type[Exception], handler_type: Type[BaseAPIException]
):
    """Register a custom exception handler mapping."""
    _exception_handlers[exception_type] = handler_type


def wrap_exception(
    exc: Exception, default_handler: Type[BaseAPIException] = BaseAPIException
) -> BaseAPIException:
    """Wrap a standard exception in an appropriate API exception.

    Useful for converting unexpected exceptions to proper API responses.
    """
    if isinstance(exc, BaseAPIException):
        return exc

    # Look for registered handler
    for exc_type, handler_type in _exception_handlers.items():
        if isinstance(exc, exc_type):
            return handler_type(
                message=str(exc), original_exception=exc, log_error=True
            )

    # Default handling
    return default_handler(message=str(exc), original_exception=exc, log_error=True)


def create_error_response(
    error_code: ErrorCode,
    message: str,
    status_code: int = 500,
    details: Optional[Dict[str, Any]] = None,
    field_errors: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Create a standardized error response dictionary.

    Useful for creating error responses without raising exceptions.
    """
    response = {
        "success": False,
        "error": {
            "code": error_code.value,
            "message": message,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "correlation_id": get_correlation_id(),
        },
    }

    if details:
        response["error"]["details"] = mask_sensitive_data(details)

    if field_errors:
        response["error"]["field_errors"] = field_errors

    return response
