"""Exhaustive Logging Module.

Features:
- Structured JSON logging format
- Correlation ID / Trace ID support
- Request start/end logging with performance timestamps
- Sensitive data masking
- Multiple log levels (info, warning, error, debug)
- Graylog-compatible format (GELF-like)
"""

import contextvars
import json
import logging
import re
import sys
import time
import traceback
import uuid
from datetime import datetime, timezone
from functools import wraps
from typing import Any, Callable, Dict, List, Optional, Set, Union

# Context variable for correlation ID (thread-safe)
_correlation_id_ctx: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "correlation_id", default=None
)

# Sensitive field patterns to mask
SENSITIVE_PATTERNS: Set[str] = {
    "password",
    "passwd",
    "pwd",
    "secret",
    "token",
    "api_key",
    "apikey",
    "api-key",
    "authorization",
    "auth",
    "bearer",
    "credential",
    "credit_card",
    "creditcard",
    "card_number",
    "cardnumber",
    "cvv",
    "ssn",
    "social_security",
    "private_key",
    "privatekey",
    "access_token",
    "refresh_token",
    "session_id",
    "sessionid",
    "cookie",
    "x-api-key",
    "db_password",
    "mysql_db_password",
    "redis_password",
}

# Regex patterns for sensitive data in values
SENSITIVE_VALUE_PATTERNS: List[re.Pattern] = [
    re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"),  # Email
    re.compile(r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b"),  # Credit card
    re.compile(r"\b\d{3}[- ]?\d{2}[- ]?\d{4}\b"),  # SSN
]


def get_correlation_id() -> Optional[str]:
    """Get current correlation ID from context."""
    return _correlation_id_ctx.get()


def set_correlation_id(correlation_id: Optional[str] = None) -> str:
    """Set correlation ID in context.

    Generates new one if not provided.
    """
    if correlation_id is None:
        correlation_id = str(uuid.uuid4())
    _correlation_id_ctx.set(correlation_id)
    return correlation_id


class CorrelationContext:
    """Context manager for correlation ID scope."""

    def __init__(self, correlation_id: Optional[str] = None):
        self.correlation_id = correlation_id or str(uuid.uuid4())
        self._token: Optional[contextvars.Token] = None

    def __enter__(self) -> str:
        self._token = _correlation_id_ctx.set(self.correlation_id)
        return self.correlation_id

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._token:
            _correlation_id_ctx.reset(self._token)


class CorrelationIdFilter(logging.Filter):
    """Logging filter that adds correlation_id to log records.

    Used for non-JSON formatters that need correlation_id in the format
    string.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        """Add correlation_id to the record."""
        record.correlation_id = get_correlation_id() or "-"
        return True


def mask_sensitive_data(data: Any, mask_char: str = "*", visible_chars: int = 4) -> Any:
    """Recursively mask sensitive data in dictionaries, lists, and strings.

    Args:
        data: Data to mask (dict, list, string, or any type)
        mask_char: Character to use for masking
        visible_chars: Number of characters to leave visible at end

    Returns:
        Masked copy of the data
    """
    if data is None:
        return None

    if isinstance(data, dict):
        masked = {}
        for key, value in data.items():
            key_lower = key.lower().replace("-", "_").replace(" ", "_")
            if any(pattern in key_lower for pattern in SENSITIVE_PATTERNS):
                if isinstance(value, str) and len(value) > visible_chars:
                    masked[key] = (
                        mask_char * (len(value) - visible_chars)
                        + value[-visible_chars:]
                    )
                elif isinstance(value, str):
                    masked[key] = mask_char * len(value)
                else:
                    masked[key] = f"[{type(value).__name__} MASKED]"
            else:
                masked[key] = mask_sensitive_data(value, mask_char, visible_chars)
        return masked

    elif isinstance(data, (list, tuple)):
        return [mask_sensitive_data(item, mask_char, visible_chars) for item in data]

    elif isinstance(data, str):
        # Check for sensitive patterns in the string value itself
        masked_value = data
        for pattern in SENSITIVE_VALUE_PATTERNS:
            if pattern.search(masked_value):
                masked_value = pattern.sub(
                    lambda m: (
                        mask_char * (len(m.group()) - visible_chars)
                        + m.group()[-visible_chars:]
                        if len(m.group()) > visible_chars
                        else mask_char * len(m.group())
                    ),
                    masked_value,
                )
        return masked_value

    return data


class JSONFormatter(logging.Formatter):
    """Custom JSON formatter for structured logging.

    Compatible with Graylog GELF format.
    """

    def __init__(
        self,
        service_name: str = "lyp-api",
        include_stack_trace: bool = True,
        mask_sensitive: bool = True,
    ):
        super().__init__()
        self.service_name = service_name
        self.include_stack_trace = include_stack_trace
        self.mask_sensitive = mask_sensitive

    def format(self, record: logging.LogRecord) -> str:
        # Base log structure (GELF-compatible)
        log_entry = {
            "version": "1.1",
            "host": self.service_name,
            "short_message": record.getMessage(),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelno,
            "level_name": record.levelname,
            "_logger_name": record.name,
            "_module": record.module,
            "_function": record.funcName,
            "_line": record.lineno,
            "_file": record.filename,
            "_correlation_id": get_correlation_id(),
            "_process_id": record.process,
            "_thread_id": record.thread,
        }

        # Add extra fields from the record
        if hasattr(record, "extra_fields"):
            extra = record.extra_fields
            if self.mask_sensitive:
                extra = mask_sensitive_data(extra)
            for key, value in extra.items():
                log_entry[f"_{key}"] = value

        # Add exception info if present
        if record.exc_info and self.include_stack_trace:
            exc_type, exc_value, exc_tb = record.exc_info
            if exc_type:
                log_entry["_exception_type"] = exc_type.__name__
                log_entry["_exception_message"] = str(exc_value)
                # Sanitize stack trace (remove sensitive file paths if needed)
                stack_trace = "".join(traceback.format_exception(*record.exc_info))
                log_entry["_stack_trace"] = stack_trace

        return json.dumps(log_entry, default=str, ensure_ascii=False)


class StructuredLogger(logging.Logger):
    """Extended logger with structured logging capabilities."""

    def __init__(self, name: str, level: int = logging.NOTSET):
        super().__init__(name, level)

    def _log_with_extra(
        self,
        level: int,
        msg: str,
        args: tuple = (),
        exc_info=None,
        extra: Optional[Dict[str, Any]] = None,
        **kwargs,
    ):
        """Internal method to log with extra structured fields."""
        if extra is None:
            extra = {}

        # Merge kwargs into extra
        extra_fields = {**kwargs, **extra}

        # Create a new LogRecord with extra_fields attribute
        record_extra = {"extra_fields": extra_fields}

        super()._log(level, msg, args, exc_info=exc_info, extra=record_extra)

    def info(self, msg: str, *args, **kwargs):
        """Log info level with optional extra fields."""
        extra = kwargs.pop("extra", None)
        if kwargs or extra:
            self._log_with_extra(logging.INFO, msg, args, extra=extra, **kwargs)
        else:
            super().info(msg, *args)

    def warning(self, msg: str, *args, **kwargs):
        """Log warning level with optional extra fields."""
        extra = kwargs.pop("extra", None)
        if kwargs or extra:
            self._log_with_extra(logging.WARNING, msg, args, extra=extra, **kwargs)
        else:
            super().warning(msg, *args)

    def error(self, msg: str, *args, **kwargs):
        """Log error level with optional extra fields."""
        extra = kwargs.pop("extra", None)
        exc_info = kwargs.pop("exc_info", None)
        if kwargs or extra or exc_info:
            self._log_with_extra(
                logging.ERROR, msg, args, exc_info=exc_info, extra=extra, **kwargs
            )
        else:
            super().error(msg, *args)

    def debug(self, msg: str, *args, **kwargs):
        """Log debug level with optional extra fields."""
        extra = kwargs.pop("extra", None)
        if kwargs or extra:
            self._log_with_extra(logging.DEBUG, msg, args, extra=extra, **kwargs)
        else:
            super().debug(msg, *args)

    def critical(self, msg: str, *args, **kwargs):
        """Log critical level with optional extra fields."""
        extra = kwargs.pop("extra", None)
        exc_info = kwargs.pop("exc_info", None)
        if kwargs or extra or exc_info:
            self._log_with_extra(
                logging.CRITICAL, msg, args, exc_info=exc_info, extra=extra, **kwargs
            )
        else:
            super().critical(msg, *args)

    def log_request_start(
        self,
        method: str,
        path: str,
        params: Optional[Dict] = None,
        headers: Optional[Dict] = None,
        body: Optional[Any] = None,
    ):
        """Log the start of an API request."""
        self.info(
            "Request started",
            event="request_start",
            method=method,
            path=path,
            params=mask_sensitive_data(params) if params else None,
            headers=mask_sensitive_data(headers) if headers else None,
            body=mask_sensitive_data(body) if body else None,
            timestamp_start=time.time(),
        )

    def log_request_end(
        self,
        method: str,
        path: str,
        status_code: int,
        duration_ms: float,
        response_size: Optional[int] = None,
    ):
        """Log the end of an API request."""
        log_level = logging.INFO if status_code < 400 else logging.WARNING
        if status_code >= 500:
            log_level = logging.ERROR

        self._log_with_extra(
            log_level,
            f"Request completed - {method} {path} - {status_code}",
            event="request_end",
            method=method,
            path=path,
            status_code=status_code,
            duration_ms=round(duration_ms, 2),
            response_size=response_size,
        )

    def log_checkpoint(self, checkpoint_name: str, **kwargs):
        """Log a key checkpoint in processing."""
        self.debug(
            f"Checkpoint: {checkpoint_name}",
            event="checkpoint",
            checkpoint=checkpoint_name,
            timestamp=time.time(),
            **kwargs,
        )

    def log_external_call_start(self, service_name: str, operation: str, **kwargs):
        """Log start of external service call."""
        self.debug(
            f"External call started: {service_name}.{operation}",
            event="external_call_start",
            service=service_name,
            operation=operation,
            timestamp_start=time.time(),
            **kwargs,
        )

    def log_external_call_end(
        self,
        service_name: str,
        operation: str,
        success: bool,
        duration_ms: float,
        **kwargs,
    ):
        """Log end of external service call."""
        log_level = logging.INFO if success else logging.WARNING
        self._log_with_extra(
            log_level,
            f"External call completed: {service_name}.{operation} - {'success' if success else 'failed'}",
            event="external_call_end",
            service=service_name,
            operation=operation,
            success=success,
            duration_ms=round(duration_ms, 2),
            **kwargs,
        )

    def log_database_query(
        self,
        operation: str,
        table: str,
        duration_ms: float,
        rows_affected: Optional[int] = None,
        **kwargs,
    ):
        """Log database query execution."""
        self.debug(
            f"Database query: {operation} on {table}",
            event="database_query",
            operation=operation,
            table=table,
            duration_ms=round(duration_ms, 2),
            rows_affected=rows_affected,
            **kwargs,
        )


def get_logger(
    name: str,
    level: Union[int, str] = logging.INFO,
    json_format: bool = True,
    service_name: str = "lyp-api",
) -> StructuredLogger:
    """Get or create a structured logger instance.

    Args:
        name: Logger name (usually __name__)
        level: Logging level (default: INFO)
        json_format: Use JSON formatter (default: True)
        service_name: Service name for log entries

    Returns:
        Configured StructuredLogger instance
    """
    # Register our custom logger class
    logging.setLoggerClass(StructuredLogger)

    # Get or create logger
    logger = logging.getLogger(name)

    # Avoid adding handlers multiple times
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)

        if json_format:
            formatter = JSONFormatter(service_name=service_name)
        else:
            # Human-readable format for local development
            formatter = logging.Formatter(
                "%(asctime)s | %(levelname)-8s | %(name)s | "
                "[%(correlation_id)s] | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
            # Add filter to inject correlation_id into records
            handler.addFilter(CorrelationIdFilter())

        handler.setFormatter(formatter)
        logger.addHandler(handler)

    # Set level
    if isinstance(level, str):
        level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(level)

    # Ensure we return a StructuredLogger
    if not isinstance(logger, StructuredLogger):
        # Create a wrapper if somehow we got a regular logger
        structured = StructuredLogger(name, level)
        structured.handlers = logger.handlers
        return structured

    return logger


def log_function(
    logger: Optional[StructuredLogger] = None,
    log_args: bool = True,
    log_result: bool = False,
    log_exceptions: bool = True,
):
    """Decorator to log function entry, exit, and exceptions.

    Args:
        logger: Logger instance (creates one if not provided)
        log_args: Whether to log function arguments
        log_result: Whether to log function result
        log_exceptions: Whether to log exceptions
    """

    def decorator(func: Callable) -> Callable:
        nonlocal logger
        if logger is None:
            logger = get_logger(func.__module__)

        @wraps(func)
        def wrapper(*args, **kwargs):
            func_name = f"{func.__module__}.{func.__name__}"
            start_time = time.time()

            # Log function entry
            entry_data = {"event": "function_entry", "function": func_name}
            if log_args:
                entry_data["args_count"] = len(args)
                entry_data["kwargs_keys"] = list(kwargs.keys())

            logger.debug(f"Entering {func_name}", **entry_data)

            try:
                result = func(*args, **kwargs)
                duration_ms = (time.time() - start_time) * 1000

                # Log function exit
                exit_data = {
                    "event": "function_exit",
                    "function": func_name,
                    "duration_ms": round(duration_ms, 2),
                    "success": True,
                }
                if log_result and result is not None:
                    exit_data["result_type"] = type(result).__name__

                logger.debug(f"Exiting {func_name}", **exit_data)
                return result

            except Exception as e:
                duration_ms = (time.time() - start_time) * 1000
                if log_exceptions:
                    logger.error(
                        f"Exception in {func_name}: {str(e)}",
                        event="function_exception",
                        function=func_name,
                        duration_ms=round(duration_ms, 2),
                        exception_type=type(e).__name__,
                        exc_info=True,
                    )
                raise

        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            func_name = f"{func.__module__}.{func.__name__}"
            start_time = time.time()

            # Log function entry
            entry_data = {"event": "function_entry", "function": func_name}
            if log_args:
                entry_data["args_count"] = len(args)
                entry_data["kwargs_keys"] = list(kwargs.keys())

            logger.debug(f"Entering {func_name}", **entry_data)

            try:
                result = await func(*args, **kwargs)
                duration_ms = (time.time() - start_time) * 1000

                # Log function exit
                exit_data = {
                    "event": "function_exit",
                    "function": func_name,
                    "duration_ms": round(duration_ms, 2),
                    "success": True,
                }
                if log_result and result is not None:
                    exit_data["result_type"] = type(result).__name__

                logger.debug(f"Exiting {func_name}", **exit_data)
                return result

            except Exception as e:
                duration_ms = (time.time() - start_time) * 1000
                if log_exceptions:
                    logger.error(
                        f"Exception in {func_name}: {str(e)}",
                        event="function_exception",
                        function=func_name,
                        duration_ms=round(duration_ms, 2),
                        exception_type=type(e).__name__,
                        exc_info=True,
                    )
                raise

        import asyncio

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return wrapper

    return decorator
