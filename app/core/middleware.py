"""Request/Response Middleware Module.

Features:
- Request context management (correlation ID)
- Comprehensive request/response logging
- Performance timing
- Error handling middleware
- Request validation middleware
"""

import json
import time
import traceback
from typing import Dict, Optional, Set
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.types import ASGIApp

from app.constants import APIEndpoints, HTTPStatus

from .exceptions import BaseAPIException, wrap_exception
from .logging import CorrelationContext, get_correlation_id, get_logger, mask_sensitive_data
from .response import ErrorResponse

logger = get_logger(__name__)


# Headers that should not be logged
SENSITIVE_HEADERS: Set[str] = {
    "authorization",
    "x-api-key",
    "api-key",
    "cookie",
    "set-cookie",
    "x-auth-token",
    "x-access-token",
}

# Paths that should be excluded from detailed logging
EXCLUDED_PATHS: Set[str] = {
    APIEndpoints.HEALTH,
    APIEndpoints.METRICS,
    APIEndpoints.DOCS,
    APIEndpoints.REDOC,
    "/openapi.json",
    "/favicon.ico",
}


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Middleware for managing request context.

    Features:
    - Generates/extracts correlation ID
    - Sets up logging context
    - Adds correlation ID to response headers
    """

    CORRELATION_ID_HEADER = "X-Correlation-ID"
    REQUEST_ID_HEADER = "X-Request-ID"

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # Extract or generate correlation ID
        correlation_id = (
            request.headers.get(self.CORRELATION_ID_HEADER)
            or request.headers.get(self.REQUEST_ID_HEADER)
            or str(uuid4())
        )

        # Set correlation ID in context
        with CorrelationContext(correlation_id):
            # Store correlation ID in request state for access in routes
            request.state.correlation_id = correlation_id

            # Process request
            response = await call_next(request)

            # Add correlation ID to response headers
            response.headers[self.CORRELATION_ID_HEADER] = correlation_id

            return response


class LoggingMiddleware(BaseHTTPMiddleware):
    """Comprehensive request/response logging middleware.

    Features:
    - Request start/end logging
    - Performance timing
    - Request parameters logging (masked)
    - Response status logging
    - Error logging
    """

    def __init__(
        self,
        app: ASGIApp,
        excluded_paths: Optional[Set[str]] = None,
        log_request_body: bool = True,
        log_response_body: bool = False,
        max_body_length: int = 10000,
    ):
        super().__init__(app)
        self.excluded_paths = excluded_paths or EXCLUDED_PATHS
        self.log_request_body = log_request_body
        self.log_response_body = log_response_body
        self.max_body_length = max_body_length

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # Skip logging for excluded paths
        if request.url.path in self.excluded_paths:
            return await call_next(request)

        # Start timing
        start_time = time.time()

        # Extract request info
        method = request.method
        path = request.url.path
        query_params = dict(request.query_params)
        client_ip = self._get_client_ip(request)

        # Get masked headers
        headers = self._get_safe_headers(request.headers)

        # Log request start
        log_data = {
            "event": "request_start",
            "method": method,
            "path": path,
            "query_params": mask_sensitive_data(query_params) if query_params else None,
            "client_ip": client_ip,
            "user_agent": headers.get("user-agent"),
        }

        # Try to get request body (if applicable)
        request_body = None
        if self.log_request_body and method in ("POST", "PUT", "PATCH"):
            try:
                # Read body and store for later use
                body_bytes = await request.body()
                if body_bytes:
                    try:
                        request_body = json.loads(body_bytes)
                        request_body = mask_sensitive_data(request_body)
                        # Truncate if too large
                        body_str = json.dumps(request_body)
                        if len(body_str) > self.max_body_length:
                            request_body = {
                                "_truncated": True,
                                "_length": len(body_str),
                            }
                    except json.JSONDecodeError:
                        request_body = {"_type": "non-json", "_length": len(body_bytes)}

                log_data["request_body"] = request_body
            except Exception:
                pass

        logger.info(
            f"Request started - {method} {path}",
            **log_data,
        )

        # Process request
        response = None
        error_occurred = False
        error_message = None

        try:
            response = await call_next(request)
        except Exception as e:
            error_occurred = True
            error_message = str(e)
            # Re-raise to be handled by error middleware
            raise

        finally:
            # Calculate duration
            duration_ms = (time.time() - start_time) * 1000

            # Log request end
            end_log_data = {
                "event": "request_end",
                "method": method,
                "path": path,
                "duration_ms": round(duration_ms, 2),
                "status_code": response.status_code if response else 500,
            }

            if error_occurred:
                end_log_data["error"] = True
                end_log_data["error_message"] = error_message

            # Determine log level based on status
            if response:
                status_code = response.status_code
                if status_code >= 500:
                    logger.error(
                        f"Request failed - {method} {path} - {status_code}",
                        **end_log_data,
                    )
                elif status_code >= 400:
                    logger.warning(
                        f"Request client error - {method} {path} - {status_code}",
                        **end_log_data,
                    )
                else:
                    logger.info(
                        f"Request completed - {method} {path} - {status_code}",
                        **end_log_data,
                    )

        return response

    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP from request headers."""
        # Check common proxy headers
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()

        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip

        # Fall back to client host
        return request.client.host if request.client else "unknown"

    def _get_safe_headers(self, headers) -> Dict[str, str]:
        """Get headers with sensitive values masked."""
        safe_headers = {}
        for key, value in headers.items():
            if key.lower() in SENSITIVE_HEADERS:
                safe_headers[key] = "[REDACTED]"
            else:
                safe_headers[key] = value
        return safe_headers


class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    """Centralized error handling middleware.

    Features:
    - Catches all exceptions
    - Converts to standardized error responses
    - Logs errors with stack traces
    - Integrates with monitoring (Graylog-ready)
    """

    def __init__(
        self,
        app: ASGIApp,
        debug: bool = False,
        include_stack_trace: bool = False,
    ):
        super().__init__(app)
        self.debug = debug
        self.include_stack_trace = include_stack_trace

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        try:
            return await call_next(request)

        except BaseAPIException as exc:
            # Our custom exceptions - already logged
            return self._create_error_response(exc)

        except Exception as exc:
            # Unexpected exceptions - wrap and log
            api_exception = wrap_exception(exc)
            return self._create_error_response(api_exception, exc)

    def _create_error_response(
        self,
        exc: BaseAPIException,
        original_exc: Optional[Exception] = None,
    ) -> JSONResponse:
        """Create JSON error response from exception."""
        response_data = exc.to_dict()

        # Add stack trace in debug mode
        if self.debug and self.include_stack_trace:
            if original_exc:
                stack = traceback.format_exception(
                    type(original_exc),
                    original_exc,
                    original_exc.__traceback__,
                )
                response_data["debug"] = {"stack_trace": "".join(stack)}

        return JSONResponse(
            status_code=exc.status_code,
            content=response_data,
            headers={"X-Correlation-ID": get_correlation_id() or ""},
        )


class PerformanceMonitoringMiddleware(BaseHTTPMiddleware):
    """Performance monitoring middleware.

    Features:
    - Tracks request duration
    - Logs slow requests
    - Collects performance metrics
    """

    def __init__(
        self,
        app: ASGIApp,
        slow_request_threshold_ms: float = 1000,
    ):
        super().__init__(app)
        self.slow_request_threshold_ms = slow_request_threshold_ms

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        start_time = time.time()

        response = await call_next(request)

        duration_ms = (time.time() - start_time) * 1000

        # Add timing header
        response.headers["X-Response-Time"] = f"{duration_ms:.2f}ms"

        # Log slow requests
        if duration_ms > self.slow_request_threshold_ms:
            logger.warning(
                f"Slow request detected - {request.method} {request.url.path}",
                event="slow_request",
                method=request.method,
                path=request.url.path,
                duration_ms=round(duration_ms, 2),
                threshold_ms=self.slow_request_threshold_ms,
            )

        return response


# FastAPI Integration


def setup_middleware(
    app: FastAPI,
    enable_logging: bool = True,
    enable_error_handling: bool = True,
    enable_performance_monitoring: bool = True,
    debug: bool = False,
    excluded_paths: Optional[Set[str]] = None,
    slow_request_threshold_ms: float = 1000,
) -> None:
    """Setup all middleware for FastAPI application.

    Args:
        app: FastAPI application instance
        enable_logging: Enable request/response logging
        enable_error_handling: Enable centralized error handling
        enable_performance_monitoring: Enable performance monitoring
        debug: Debug mode (includes stack traces in errors)
        excluded_paths: Paths to exclude from logging
        slow_request_threshold_ms: Threshold for slow request warnings

    Usage:
        from app.core.middleware import setup_middleware

        app = FastAPI()
        setup_middleware(app, debug=settings.DEBUG)
    """
    # Note: Middleware is applied in reverse order (last added runs first)

    # 1. Request Context (runs first - sets up correlation ID)
    app.add_middleware(RequestContextMiddleware)

    # 2. Performance Monitoring
    if enable_performance_monitoring:
        app.add_middleware(
            PerformanceMonitoringMiddleware,
            slow_request_threshold_ms=slow_request_threshold_ms,
        )

    # 3. Logging
    if enable_logging:
        app.add_middleware(
            LoggingMiddleware,
            excluded_paths=excluded_paths or EXCLUDED_PATHS,
        )

    # 4. Error Handling (runs last - catches all errors)
    if enable_error_handling:
        app.add_middleware(
            ErrorHandlerMiddleware,
            debug=debug,
            include_stack_trace=debug,
        )

    logger.info(
        "Middleware setup complete",
        event="middleware_setup",
        logging=enable_logging,
        error_handling=enable_error_handling,
        performance_monitoring=enable_performance_monitoring,
        debug=debug,
    )


# Exception Handlers


async def api_exception_handler(
    request: Request, exc: BaseAPIException
) -> JSONResponse:
    """FastAPI exception handler for BaseAPIException.

    Usage:
        app.add_exception_handler(BaseAPIException, api_exception_handler)
    """
    return JSONResponse(
        status_code=exc.status_code,
        content=exc.to_dict(),
        headers={"X-Correlation-ID": get_correlation_id() or ""},
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """FastAPI exception handler for generic exceptions.

    Usage:
        app.add_exception_handler(Exception, generic_exception_handler)
    """
    api_exception = wrap_exception(exc)
    return JSONResponse(
        status_code=api_exception.status_code,
        content=api_exception.to_dict(),
        headers={"X-Correlation-ID": get_correlation_id() or ""},
    )


def setup_exception_handlers(app: FastAPI) -> None:
    """Setup exception handlers for FastAPI application.

    Args:
        app: FastAPI application instance
    """
    from fastapi import HTTPException
    from fastapi.exceptions import RequestValidationError

    # Handle our custom exceptions
    app.add_exception_handler(BaseAPIException, api_exception_handler)

    # Handle FastAPI HTTPException
    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        from .exceptions import ErrorCode

        error_response = ErrorResponse.create(
            code=(
                ErrorCode.INTERNAL_ERROR.value
                if exc.status_code >= 500
                else ErrorCode.VALIDATION_ERROR.value
            ),
            message=str(exc.detail),
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=error_response.to_dict(),
            headers={"X-Correlation-ID": get_correlation_id() or ""},
        )

    # Handle Pydantic validation errors
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ):
        field_errors = []
        for error in exc.errors():
            field_errors.append(
                {
                    "field": ".".join(str(loc) for loc in error["loc"]),
                    "message": error["msg"],
                    "type": error["type"],
                }
            )

        error_response = ErrorResponse.validation_error(
            message="Request validation failed",
            field_errors=field_errors,
        )
        return JSONResponse(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            content=error_response.to_dict(),
            headers={"X-Correlation-ID": get_correlation_id() or ""},
        )

    logger.info("Exception handlers setup complete", event="exception_handlers_setup")
