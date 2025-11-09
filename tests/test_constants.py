"""
Unit Tests for Constants Module

Tests for:
- Environment constants
- API endpoints
- HTTP status codes
- Error codes
- Messages
- Cache keys
- Limits
"""

import pytest


class TestEnvironmentConstants:
    """Tests for Environment enum."""

    def test_environment_values(self):
        """Test all environment values are defined."""
        from app.constants import Environment

        assert Environment.LOCAL.value == "local"
        assert Environment.DEV.value == "dev"
        assert Environment.STAGING.value == "staging"
        assert Environment.PRODUCTION.value == "production"
        assert Environment.TEST.value == "test"

    def test_environment_is_string_enum(self):
        """Test Environment is a string enum."""
        from app.constants import Environment

        assert isinstance(Environment.LOCAL.value, str)
        assert str(Environment.LOCAL) == "Environment.LOCAL"


class TestAPIEndpoints:
    """Tests for APIEndpoints class."""

    def test_root_endpoint(self):
        """Test root endpoint."""
        from app.constants import APIEndpoints

        assert APIEndpoints.ROOT == "/"

    def test_health_endpoint(self):
        """Test health endpoint."""
        from app.constants import APIEndpoints

        assert APIEndpoints.HEALTH == "/health"

    def test_properties_endpoints(self):
        """Test properties endpoints."""
        from app.constants import APIEndpoints

        assert APIEndpoints.PROPERTIES == "/v1/properties"
        assert APIEndpoints.PROPERTY_BY_ID == "/v1/properties/{product_id}"

    def test_property_detail_method(self):
        """Test property_detail method."""
        from app.constants import APIEndpoints

        result = APIEndpoints.property_detail(123)
        assert result == "/v1/properties/123"

    def test_cache_endpoints(self):
        """Test cache-related endpoints."""
        from app.constants import APIEndpoints

        assert APIEndpoints.CACHE_SETUP == "/lyp_cache/setup"
        assert APIEndpoints.CACHE_REFRESH == "/lyp_cache/refresh"

    def test_documentation_endpoints(self):
        """Test documentation endpoints."""
        from app.constants import APIEndpoints

        assert APIEndpoints.DOCS == "/docs"
        assert APIEndpoints.REDOC == "/redoc"


class TestHTTPStatus:
    """Tests for HTTPStatus enum."""

    def test_success_codes(self):
        """Test success status codes."""
        from app.constants import HTTPStatus

        assert HTTPStatus.OK == 200
        assert HTTPStatus.CREATED == 201
        assert HTTPStatus.ACCEPTED == 202
        assert HTTPStatus.NO_CONTENT == 204

    def test_client_error_codes(self):
        """Test client error status codes."""
        from app.constants import HTTPStatus

        assert HTTPStatus.BAD_REQUEST == 400
        assert HTTPStatus.UNAUTHORIZED == 401
        assert HTTPStatus.FORBIDDEN == 403
        assert HTTPStatus.NOT_FOUND == 404
        assert HTTPStatus.CONFLICT == 409
        assert HTTPStatus.UNPROCESSABLE_ENTITY == 422
        assert HTTPStatus.TOO_MANY_REQUESTS == 429

    def test_server_error_codes(self):
        """Test server error status codes."""
        from app.constants import HTTPStatus

        assert HTTPStatus.INTERNAL_SERVER_ERROR == 500
        assert HTTPStatus.BAD_GATEWAY == 502
        assert HTTPStatus.SERVICE_UNAVAILABLE == 503
        assert HTTPStatus.GATEWAY_TIMEOUT == 504

    def test_http_status_is_int_enum(self):
        """Test HTTPStatus is an IntEnum."""
        from app.constants import HTTPStatus

        assert isinstance(HTTPStatus.OK.value, int)
        assert int(HTTPStatus.OK) == 200


class TestErrorCodes:
    """Tests for ErrorCode enum."""

    def test_validation_error_codes(self):
        """Test validation error codes."""
        from app.constants import ErrorCode

        assert ErrorCode.VALIDATION_ERROR.value == "VALIDATION_ERROR"
        assert ErrorCode.INVALID_INPUT.value == "INVALID_INPUT"
        assert ErrorCode.MISSING_REQUIRED_FIELD.value == "MISSING_REQUIRED_FIELD"

    def test_auth_error_codes(self):
        """Test authentication error codes."""
        from app.constants import ErrorCode

        assert ErrorCode.UNAUTHORIZED.value == "UNAUTHORIZED"
        assert ErrorCode.FORBIDDEN.value == "FORBIDDEN"
        assert ErrorCode.INVALID_TOKEN.value == "INVALID_TOKEN"

    def test_resource_error_codes(self):
        """Test resource error codes."""
        from app.constants import ErrorCode

        assert ErrorCode.NOT_FOUND.value == "NOT_FOUND"
        assert ErrorCode.ALREADY_EXISTS.value == "ALREADY_EXISTS"
        assert ErrorCode.CONFLICT.value == "CONFLICT"

    def test_server_error_codes(self):
        """Test server error codes."""
        from app.constants import ErrorCode

        assert ErrorCode.INTERNAL_ERROR.value == "INTERNAL_ERROR"
        assert ErrorCode.DATABASE_ERROR.value == "DATABASE_ERROR"
        assert ErrorCode.EXTERNAL_SERVICE_ERROR.value == "EXTERNAL_SERVICE_ERROR"


class TestMessages:
    """Tests for Messages class."""

    def test_api_running_message(self):
        """Test API running message."""
        from app.constants import Messages

        assert Messages.API_RUNNING == "CuddlyNest LYP API is running"

    def test_success_messages(self):
        """Test success messages."""
        from app.constants import Messages

        assert Messages.SUCCESS == "Success"
        assert Messages.CREATED == "Resource created successfully"
        assert Messages.UPDATED == "Resource updated successfully"

    def test_idempotency_messages(self):
        """Test idempotency-related messages."""
        from app.constants import Messages

        assert "Idempotency-Key" in Messages.IDEMPOTENCY_KEY_REQUIRED
        assert "Idempotency-Key" in Messages.IDEMPOTENCY_KEY_CONFLICT

    def test_validation_messages(self):
        """Test validation messages."""
        from app.constants import Messages

        assert "product_id" in Messages.PRODUCT_ID_REQUIRED
        assert "JSON" in Messages.INVALID_JSON_PAYLOAD


class TestCacheKeys:
    """Tests for CacheKeys class."""

    def test_cache_prefixes(self):
        """Test cache key prefixes."""
        from app.constants import CacheKeys

        assert CacheKeys.IDEMPOTENCY_PREFIX == "idempotency"
        assert CacheKeys.CONFLICT_PREFIX == "conflict"
        assert CacheKeys.BOOTSTRAP_PREFIX == "bootstrap"

    def test_idempotency_key_method(self):
        """Test idempotency_key method."""
        from app.constants import CacheKeys

        result = CacheKeys.idempotency_key("test-key", "fingerprint123")
        assert "idempotency" in result
        assert "test-key" in result
        assert "fingerprint123" in result

    def test_conflict_key_method(self):
        """Test conflict_key method."""
        from app.constants import CacheKeys

        result = CacheKeys.conflict_key("test-key")
        assert "conflict" in result
        assert "test-key" in result


class TestLimits:
    """Tests for Limits class."""

    def test_cache_limits(self):
        """Test cache-related limits."""
        from app.constants import Limits

        assert Limits.DEFAULT_CACHE_TTL == 3600
        assert Limits.IDEMPOTENCY_TTL == 86400
        assert Limits.CACHE_MAX_SIZE == 1000

    def test_timeout_limits(self):
        """Test timeout limits."""
        from app.constants import Limits

        assert Limits.DEFAULT_TIMEOUT == 30
        assert Limits.DATABASE_TIMEOUT == 60
        assert Limits.EXTERNAL_SERVICE_TIMEOUT == 30

    def test_retry_limits(self):
        """Test retry-related limits."""
        from app.constants import Limits

        assert Limits.DEFAULT_RETRY_ATTEMPTS == 3
        assert Limits.DEFAULT_RETRY_DELAY == 1.0
        assert Limits.MAX_RETRY_DELAY == 60.0
        assert Limits.RETRY_BACKOFF_MULTIPLIER == 2.0

    def test_size_limits(self):
        """Test size limits."""
        from app.constants import Limits

        assert Limits.MAX_FILE_SIZE == 10 * 1024 * 1024  # 10 MB
        assert Limits.MAX_IMAGES_PER_REQUEST == 20
        assert Limits.MAX_PAGINATION_SIZE == 100
        assert Limits.DEFAULT_PAGE_SIZE == 20


class TestHeaders:
    """Tests for Headers enum."""

    def test_common_headers(self):
        """Test common header constants."""
        from app.constants import Headers

        assert Headers.IDEMPOTENCY_KEY.value == "Idempotency-Key"
        assert Headers.X_API_KEY.value == "x-api-key"
        assert Headers.CONTENT_TYPE.value == "Content-Type"


class TestContentTypes:
    """Tests for ContentTypes enum."""

    def test_content_types(self):
        """Test content type constants."""
        from app.constants import ContentTypes

        assert ContentTypes.APPLICATION_JSON.value == "application/json"
        assert ContentTypes.MULTIPART_FORM_DATA.value == "multipart/form-data"


class TestDatabaseTables:
    """Tests for DatabaseTables enum."""

    def test_table_names(self):
        """Test database table name constants."""
        from app.constants import DatabaseTables

        assert DatabaseTables.FC_PRODUCT.value == "fc_product"
        assert DatabaseTables.FC_RENTAL_PHOTOS.value == "fc_rental_photos"
        assert DatabaseTables.FC_BED_TYPES.value == "fc_bed_types"
        assert DatabaseTables.FC_CURRENCY.value == "fc_currency"


class TestPropertySections:
    """Tests for PropertySections enum."""

    def test_section_names(self):
        """Test property section constants."""
        from app.constants import PropertySections

        assert PropertySections.PROPERTY_TYPES.value == "property_types"
        assert PropertySections.LOCATION.value == "location"
        assert PropertySections.PRICING.value == "pricing"
        assert PropertySections.SAVE_IMAGES.value == "save_images"
