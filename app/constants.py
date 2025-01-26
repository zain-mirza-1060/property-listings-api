"""Centralized Constants Module.

This module provides a single source of truth for all constants used across the application.
Import from this module to prevent hardcoded strings throughout the codebase.

Categories:
- Environment Constants
- API Endpoints
- HTTP Status Codes
- Configuration Keys
- Parameter Store Keys
- Error Codes (re-exported from exceptions)
- Common Messages
- Cache Keys
- Database Constants
"""

from enum import Enum, IntEnum
from typing import Dict, Final

from app.core.exceptions import ErrorCode

# Environment Constants


class Environment(str, Enum):
    """Application environment types."""

    LOCAL = "local"
    DEV = "dev"
    STAGING = "staging"
    PRODUCTION = "production"
    TEST = "test"


# Environment display names
ENVIRONMENT_DISPLAY_NAMES: Dict[str, str] = {
    Environment.LOCAL.value: "Local Development",
    Environment.DEV.value: "Development",
    Environment.STAGING.value: "Staging",
    Environment.PRODUCTION.value: "Production",
    Environment.TEST.value: "Test",
}


# API Endpoints


class APIEndpoints:
    """API endpoint path constants."""

    # API Version prefix
    V1_PREFIX: Final[str] = "/v1"

    # Properties endpoints
    PROPERTIES: Final[str] = "/v1/properties"
    PROPERTY_BY_ID: Final[str] = "/v1/properties/{product_id}"

    # Health & Monitoring endpoints
    ROOT: Final[str] = "/"
    HEALTH: Final[str] = "/health"
    METRICS: Final[str] = "/metrics"

    # Bootstrap/Cache endpoints
    PROPERTY_BOOTSTRAP: Final[str] = "/property_bootstrap"
    CACHE_SETUP: Final[str] = "/lyp_cache/setup"
    CACHE_REFRESH: Final[str] = "/lyp_cache/refresh"

    # Documentation endpoints
    DOCS: Final[str] = "/docs"
    REDOC: Final[str] = "/redoc"

    @classmethod
    def property_detail(cls, product_id: int) -> str:
        """Get property detail endpoint for specific product."""
        return cls.PROPERTY_BY_ID.format(product_id=product_id)


# HTTP Status Codes


class HTTPStatus(IntEnum):
    """HTTP status codes used in the application."""

    # Success
    OK = 200
    CREATED = 201
    ACCEPTED = 202
    NO_CONTENT = 204

    # Client Errors
    BAD_REQUEST = 400
    UNAUTHORIZED = 401
    FORBIDDEN = 403
    NOT_FOUND = 404
    METHOD_NOT_ALLOWED = 405
    CONFLICT = 409
    UNPROCESSABLE_ENTITY = 422
    TOO_MANY_REQUESTS = 429

    # Server Errors
    INTERNAL_SERVER_ERROR = 500
    BAD_GATEWAY = 502
    SERVICE_UNAVAILABLE = 503
    GATEWAY_TIMEOUT = 504


# Configuration Keys


class ConfigKeys:
    """Configuration key constants."""

    # Application
    APP_NAME: Final[str] = "APP_NAME"
    ENV: Final[str] = "ENV"
    DEBUG: Final[str] = "DEBUG"
    LOG_LEVEL: Final[str] = "LOG_LEVEL"

    # Database
    DB_ENV: Final[str] = "DB_ENV"
    MYSQL_DB_HOST: Final[str] = "MYSQL_DB_HOST"
    MYSQL_DB_PORT: Final[str] = "MYSQL_DB_PORT"
    MYSQL_DB_NAME: Final[str] = "MYSQL_DB_NAME"
    MYSQL_DB_USERNAME: Final[str] = "MYSQL_DB_USERNAME"
    MYSQL_DB_PASSWORD: Final[str] = "MYSQL_DB_PASSWORD"

    # Redis
    REDIS_URL: Final[str] = "REDIS_URL"

    # API Keys
    DEV_API_KEY: Final[str] = "DEV_API_KEY"
    STAGING_API_KEY: Final[str] = "STAGING_API_KEY"
    PRODUCTION_API_KEY: Final[str] = "PRODUCTION_API_KEY"

    # Cache
    CACHE_TTL: Final[str] = "CACHE_TTL"
    CACHE_MAX_SIZE: Final[str] = "CACHE_MAX_SIZE"

    # Features
    USE_FAKE_REPO: Final[str] = "USE_FAKE_REPO"
    IDEMPOTENCY_BACKEND: Final[str] = "IDEMPOTENCY_BACKEND"
    CHILD_AGES_ENABLED: Final[str] = "CHILD_AGES_ENABLED"

    # External Services
    GEOLOCATION_API_URL: Final[str] = "GEOLOCATION_API_URL"
    ES_HOST_V7: Final[str] = "ES_HOST_V7"


# Parameter Store Keys


class ParameterStoreKeys:
    """AWS SSM Parameter Store key constants."""

    # Path template
    PATH_TEMPLATE: Final[str] = "/cuddlynest/api/{env}/stays-accesskeys"

    # Individual parameter keys (as they appear in Parameter Store)
    MYSQL_DB_HOST: Final[str] = "MYSQL_DB_HOST"
    MYSQL_DB_PORT: Final[str] = "MYSQL_DB_PORT"
    MYSQL_DB_USERNAME: Final[str] = "MYSQL_DB_USERNAME"
    MYSQL_DB_PASSWORD: Final[str] = "MYSQL_DB_PASSWORD"
    MYSQL_DB_NAME: Final[str] = "MYSQL_DB_NAME"
    REDIS_URL: Final[str] = "REDIS_URL"
    DEV_API_KEY: Final[str] = "dev_api_key"
    STAGING_API_KEY: Final[str] = "staging_api_key"
    PRODUCTION_API_KEY: Final[str] = "production_api_key"
    ES_HOST_V7: Final[str] = "ES_HOST_V7"

    @classmethod
    def get_path(cls, env: str) -> str:
        """Get the Parameter Store path for an environment."""
        return cls.PATH_TEMPLATE.format(env=env)


# Import and re-export ErrorCode for convenience
# Additional application-specific error codes
class AppErrorCode(str, Enum):
    """Application-specific error codes beyond standard HTTP errors."""

    # Business Logic Errors
    INVALID_SECTION = "INVALID_SECTION"
    PRODUCT_NOT_FOUND = "PRODUCT_NOT_FOUND"
    UNIT_NOT_FOUND = "UNIT_NOT_FOUND"
    INVALID_PROPERTY_TYPE = "INVALID_PROPERTY_TYPE"
    INVALID_USER_CONTEXT = "INVALID_USER_CONTEXT"

    # Idempotency Errors
    IDEMPOTENCY_KEY_REQUIRED = "IDEMPOTENCY_KEY_REQUIRED"
    IDEMPOTENCY_KEY_CONFLICT = "IDEMPOTENCY_KEY_CONFLICT"

    # File Upload Errors
    FILE_REQUIRED = "FILE_REQUIRED"
    INVALID_FILE_TYPE = "INVALID_FILE_TYPE"
    FILE_TOO_LARGE = "FILE_TOO_LARGE"

    # Bootstrap Errors
    BOOTSTRAP_NOT_FOUND = "BOOTSTRAP_NOT_FOUND"
    INVALID_BOOTSTRAP_DATA = "INVALID_BOOTSTRAP_DATA"


# Common Messages


class Messages:
    """Common message constants used in responses."""

    # API Messages
    API_RUNNING: Final[str] = "CuddlyNest LYP API is running"

    # Success Messages
    SUCCESS: Final[str] = "Success"
    CREATED: Final[str] = "Resource created successfully"
    UPDATED: Final[str] = "Resource updated successfully"
    DELETED: Final[str] = "Resource deleted successfully"

    # Property Messages
    PROPERTY_SAVED: Final[str] = "Property saved successfully"
    PROPERTY_UPDATED: Final[str] = "Property updated successfully"
    PROPERTY_FETCHED: Final[str] = "Property fetched successfully"
    PROPERTY_NOT_FOUND: Final[str] = "Property not found"

    # Validation Messages
    VALIDATION_FAILED: Final[str] = "Validation failed"
    INVALID_INPUT: Final[str] = "Invalid input provided"
    MISSING_REQUIRED_FIELD: Final[str] = "Required field is missing"

    # Auth Messages
    UNAUTHORIZED: Final[str] = "Authentication required"
    FORBIDDEN: Final[str] = "Permission denied"
    INVALID_API_KEY: Final[str] = "Invalid API key"

    # Error Messages
    INTERNAL_ERROR: Final[str] = "An internal error occurred"
    SERVICE_UNAVAILABLE: Final[str] = "Service temporarily unavailable"

    # Idempotency Messages
    IDEMPOTENCY_KEY_REQUIRED: Final[str] = "Idempotency-Key header is required"
    IDEMPOTENCY_KEY_CONFLICT: Final[str] = (
        "Idempotency-Key reused with different request"
    )


# Cache Keys


class CacheKeys:
    """Redis/Cache key constants and patterns."""

    # Key prefixes
    IDEMPOTENCY_PREFIX: Final[str] = "idempotency"
    CONFLICT_PREFIX: Final[str] = "conflict"
    BOOTSTRAP_PREFIX: Final[str] = "bootstrap"
    SESSION_PREFIX: Final[str] = "session"

    # Key templates
    IDEMPOTENCY_KEY_TEMPLATE: Final[str] = "idempotency:{key}:{fingerprint}"
    CONFLICT_KEY_TEMPLATE: Final[str] = "conflict:{key}"
    BOOTSTRAP_KEY_TEMPLATE: Final[str] = "bootstrap:{env}:{version}"

    @classmethod
    def idempotency_key(cls, key: str, fingerprint: str) -> str:
        """Generate idempotency cache key."""
        return cls.IDEMPOTENCY_KEY_TEMPLATE.format(key=key, fingerprint=fingerprint)

    @classmethod
    def conflict_key(cls, key: str) -> str:
        """Generate conflict cache key."""
        return cls.CONFLICT_KEY_TEMPLATE.format(key=key)


# Database Constants


class DatabaseTables:
    """Database table name constants."""

    # Core tables
    FC_PRODUCT: Final[str] = "fc_product"
    FC_RENTAL_PHOTOS: Final[str] = "fc_rental_photos"
    FC_SCHEDULE_V3: Final[str] = "fc_schedule_v3"
    FC_UNITS_SCHEDULE_V2: Final[str] = "fc_units_schedule_v2"
    FC_CALENDAR_EVENTS: Final[str] = "fc_calendar_events"
    FC_PRODUCT_PRICING: Final[str] = "fc_product_pricing"
    FC_LOG_LDP_AVAILABILITY: Final[str] = "fc_log_ldp_availability"

    # Bootstrap/lookup tables
    FC_BED_TYPES: Final[str] = "fc_bed_types"
    FC_PROPERTY_TYPES: Final[str] = "fc_property_types"
    FC_SUB_PROPERTY_TYPES: Final[str] = "fc_sub_property_types"
    FC_HOUSE_RULES: Final[str] = "fc_house_rules"
    FC_CURRENCY: Final[str] = "fc_currency"
    FC_FEE_TYPES: Final[str] = "fc_fee_types"
    FC_LANGUAGES: Final[str] = "fc_languages"
    FC_COUNTRY: Final[str] = "fc_country"
    FC_LIST_VALUES: Final[str] = "fc_list_values"

    # Cache table
    LNP_BOOTSTRAP_CACHE: Final[str] = "lnp_bootstrap_cache"


# Property Section Names


class PropertySections:
    """Property section name constants for API operations."""

    PROPERTY_TYPES: Final[str] = "property_types"
    BED_TYPES: Final[str] = "bed_types"
    LOCATION: Final[str] = "location"
    FACILITIES: Final[str] = "facilities"
    AMENITIES: Final[str] = "amenities"
    RULES: Final[str] = "rules"
    DESCRIPTION: Final[str] = "description"
    PRICING: Final[str] = "pricing"
    AVAILABILITY_CALENDAR: Final[str] = "availability_calendar"
    SAVE_IMAGES: Final[str] = "save_images"
    SAVE_UNIT_IMAGES: Final[str] = "save_unit_images"
    DELETE_IMAGES: Final[str] = "delete_images"


# HTTP Headers


class Headers:
    """HTTP header name constants."""

    # Authentication
    API_KEY: Final[str] = "x-api-key"
    AUTHORIZATION: Final[str] = "X-Authorization"

    # Idempotency
    IDEMPOTENCY_KEY: Final[str] = "Idempotency-Key"

    # Content
    CONTENT_TYPE: Final[str] = "Content-Type"
    ACCEPT: Final[str] = "Accept"

    # Correlation
    CORRELATION_ID: Final[str] = "X-Correlation-ID"
    REQUEST_ID: Final[str] = "X-Request-ID"

    # CORS
    ORIGIN: Final[str] = "Origin"
    ACCESS_CONTROL_ALLOW_ORIGIN: Final[str] = "Access-Control-Allow-Origin"


# Content Types


class ContentTypes:
    """Content type constants."""

    JSON: Final[str] = "application/json"
    FORM_DATA: Final[str] = "multipart/form-data"
    FORM_URLENCODED: Final[str] = "application/x-www-form-urlencoded"
    TEXT_PLAIN: Final[str] = "text/plain"
    TEXT_HTML: Final[str] = "text/html"


# Timeouts and Limits


class Limits:
    """Timeout and limit constants."""

    # Cache TTL (seconds)
    DEFAULT_CACHE_TTL: Final[int] = 3600
    IDEMPOTENCY_TTL: Final[int] = 86400
    BOOTSTRAP_CACHE_TTL: Final[int] = 3600
    CACHE_MAX_SIZE: Final[int] = 1000

    # Request timeouts (seconds)
    DEFAULT_TIMEOUT: Final[int] = 30
    DATABASE_TIMEOUT: Final[int] = 60
    EXTERNAL_SERVICE_TIMEOUT: Final[int] = 30

    # Retry configuration
    DEFAULT_RETRY_ATTEMPTS: Final[int] = 3
    DEFAULT_RETRY_DELAY: Final[float] = 1.0
    MAX_RETRY_DELAY: Final[float] = 60.0
    RETRY_BACKOFF_MULTIPLIER: Final[float] = 2.0

    # Size limits
    MAX_FILE_SIZE: Final[int] = 10 * 1024 * 1024
    MAX_IMAGES_PER_REQUEST: Final[int] = 20
    MAX_PAGINATION_SIZE: Final[int] = 100
    DEFAULT_PAGE_SIZE: Final[int] = 20


# Re-export commonly used constants for convenience

__all__ = [
    # Enums
    "Environment",
    "HTTPStatus",
    "ErrorCode",
    "AppErrorCode",
    # Classes
    "APIEndpoints",
    "ConfigKeys",
    "ParameterStoreKeys",
    "Messages",
    "CacheKeys",
    "DatabaseTables",
    "PropertySections",
    "Headers",
    "ContentTypes",
    "Limits",
    # Dicts
    "ENVIRONMENT_DISPLAY_NAMES",
]
