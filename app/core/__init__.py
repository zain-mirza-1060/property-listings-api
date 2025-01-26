"""Core Framework Module for CuddlyNest LYP API.

This module provides standardized implementations for:
- Exhaustive Logging (JSON structured logs with correlation IDs)
- Robust Error Handling (Custom exceptions and centralized handling)
- Centralized Input Validation
- Reusable Utilities

All components are designed for cross-microservice reusability.
"""

from .exceptions import (
    BaseAPIException,
    ConfigurationError,
    DatabaseError,
    ExternalServiceError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
    ValidationError,
)
from .logging import CorrelationContext, get_correlation_id, get_logger, mask_sensitive_data, set_correlation_id
# Note: middleware is not imported here to avoid circular import with app.constants
# Import directly from app.core.middleware when needed
from .response import APIResponse, ErrorResponse
from .utilities import DateTimeUtils, deep_merge, flatten_dict, generate_uuid, safe_get, slugify, truncate_string
from .validation import (
    ConfigValidator,
    EnvValidator,
    InputValidator,
    validate_api_payload,
    validate_config,
    validate_env_vars,
    validate_external_response,
)

__all__ = [
    # Logging
    "get_logger",
    "get_correlation_id",
    "set_correlation_id",
    "mask_sensitive_data",
    "CorrelationContext",
    # Exceptions
    "BaseAPIException",
    "ValidationError",
    "NotFoundError",
    "PermissionDeniedError",
    "DatabaseError",
    "ExternalServiceError",
    "ConfigurationError",
    "RateLimitError",
    # Response
    "APIResponse",
    "ErrorResponse",
    # Validation
    "InputValidator",
    "ConfigValidator",
    "EnvValidator",
    "validate_api_payload",
    "validate_config",
    "validate_env_vars",
    "validate_external_response",
    # Utilities
    "DateTimeUtils",
    "generate_uuid",
    "safe_get",
    "deep_merge",
    "flatten_dict",
    "truncate_string",
    "slugify",
    # Note: Middleware not exported here - import directly from app.core.middleware
]
