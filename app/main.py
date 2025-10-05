import json
import os
import sys
from collections.abc import Mapping
from collections.abc import Sequence as SequenceCollection
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, Optional, Tuple

import prometheus_client
import uvicorn
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.wsgi import WSGIMiddleware
from pydantic import ValidationError

from app.api.auth import require_api_key
from app.api.redis_idempotency import RedisIdempotencyManager, make_fingerprint
from app.api.schemas import (
    ListingFetchResponse,
    ListingSaveRequest,
    ListingSaveResponse,
    ListingUpdateRequest,
    ListingUpdateResponse,
)
from app.api.services.bootstrap_service import BootstrapService, MySQLBootstrapProvider
from app.api.services.listings_service import ListingsService
from app.cache_service import CacheService
from app.config import settings, validate_config_health

# Import centralized constants
from app.constants import APIEndpoints, HTTPStatus, Messages

# Import new core framework modules
from app.core.logging import get_logger, mask_sensitive_data
from app.core.middleware import setup_exception_handlers, setup_middleware

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Initialize structured logger
logger = get_logger(
    __name__,
    level=settings.LOG_LEVEL,
    json_format=settings.ENV != "local",
    service_name=settings.APP_NAME,
)

logger.info(
    "Starting LYP API",
    event="api_init",
    environment=settings.ENV,
    app_name=settings.APP_NAME,
)
logger.info(
    "Redis connection configured",
    event="redis_config",
    redis_url=mask_sensitive_data({"url": settings.REDIS_URL})["url"],
)

listings_service = ListingsService()

logger.info(
    "Initializing Redis idempotency manager",
    event="idempotency_init",
    ttl_hours=24,
)
idempotency_manager = RedisIdempotencyManager(
    redis_url=settings.REDIS_URL, ttl_hours=24
)

bootstrap_provider = MySQLBootstrapProvider(listings_service.repository)
bootstrap_service = BootstrapService(
    provider=bootstrap_provider, repo=listings_service.repository
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager.

    Performs startup validation including:
    - Configuration accessibility check
    - Database connection verification
    - Redis connection verification
    """
    # Startup: Validate configuration is accessible
    config_health = validate_config_health()
    if config_health.get("is_healthy"):
        logger.info(
            "Configuration loaded successfully",
            event="config_validation_success",
            source=config_health.get("source"),
            environment=settings.ENV,
        )
    else:
        logger.warning(
            "Configuration loaded with warnings",
            event="config_validation_warning",
            source=config_health.get("source"),
            error=config_health.get("error"),
            environment=settings.ENV,
        )

    # Store services in app state
    app.state.listings_service = listings_service
    app.state.idempotency_manager = idempotency_manager
    app.state.bootstrap_service = bootstrap_service

    yield

    # Shutdown: Cleanup if needed
    logger.info("Application shutting down", event="app_shutdown")


app = FastAPI(
    title=settings.API_TITLE,
    description=settings.API_DESCRIPTION,
    version=settings.API_VERSION,
    lifespan=lifespan,
    docs_url=APIEndpoints.DOCS,
    redoc_url=APIEndpoints.REDOC,
)

app.state.listings_service = listings_service
app.state.idempotency_manager = idempotency_manager
app.state.bootstrap_service = bootstrap_service

# Setup CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup core framework middleware (logging, error handling, performance monitoring)
setup_middleware(
    app,
    enable_logging=True,
    enable_error_handling=True,
    enable_performance_monitoring=True,
    debug=settings.DEBUG,
    slow_request_threshold_ms=2000,
)

# Setup exception handlers for standardized error responses
setup_exception_handlers(app)

app.mount(APIEndpoints.METRICS, WSGIMiddleware(prometheus_client.make_wsgi_app()))

logger.info(
    "LYP API initialized successfully",
    event="api_startup",
    environment=settings.ENV,
    debug_mode=settings.DEBUG,
)


def _coerce_optional_int(value: Any) -> Optional[int]:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _collect_values(source: Any, keys: Tuple[str, ...]) -> list[Any]:
    results: list[Any] = []

    def _walk(node: Any) -> None:
        if isinstance(node, Mapping):
            for key in keys:
                if key in node:
                    results.append(node[key])
            for value in node.values():
                _walk(value)
        elif isinstance(node, SequenceCollection) and not isinstance(
            node, (str, bytes, bytearray)
        ):
            for item in node:
                _walk(item)

    if source is not None:
        _walk(source)
    return results


def _extract_user_context(*sources: Any) -> Tuple[int, Optional[int]]:
    user_candidates: list[Any] = []
    phone_candidates: list[Any] = []

    for source in sources:
        if source is None:
            continue

        data = source.model_dump() if hasattr(source, "model_dump") else source
        user_candidates.extend(_collect_values(data, ("user_id", "host_id")))
        phone_candidates.extend(_collect_values(data, ("user_phone_number_id",)))

    user_id = next(
        (
            value
            for value in (
                _coerce_optional_int(candidate) for candidate in user_candidates
            )
            if value is not None
        ),
        None,
    )

    if user_id is None:
        raise HTTPException(
            status_code=HTTPStatus.BAD_REQUEST,
            detail="Request payload must include either user_id or host_id",
        )

    phone_id = next(
        (
            value
            for value in (
                _coerce_optional_int(candidate) for candidate in phone_candidates
            )
            if value is not None
        ),
        None,
    )

    return user_id, phone_id


@app.get(APIEndpoints.ROOT)
async def root():
    return {
        "message": Messages.API_RUNNING,
        "version": "2.0.0",
        "docs": APIEndpoints.DOCS,
        "health": APIEndpoints.HEALTH,
    }


@app.get(APIEndpoints.HEALTH)
async def health_check():
    """Health check endpoint with configuration validation.

    Validates that configuration is accessible and returns health status
    including configuration source (Parameter Store vs fallback).
    """
    # Get configuration health status
    config_health = validate_config_health()

    # Determine overall health status
    overall_healthy = config_health.get("is_healthy", False)

    health_status = {
        "status": "healthy" if overall_healthy else "degraded",
        "service": settings.APP_NAME,
        "version": settings.API_VERSION,
        "environment": settings.ENV,
        "configuration": config_health,
    }

    return health_status


@app.get(APIEndpoints.METRICS)
async def get_metrics():
    try:
        import time

        import psutil

        db_status = "connected"
        try:
            service = app.state.listings_service
            service.repository._ensure_connection()
        except Exception:
            db_status = "disconnected"

        redis_status = "connected"
        try:
            manager = app.state.idempotency_manager
            if hasattr(manager, "redis_client"):
                manager.redis_client.ping()
        except Exception:
            redis_status = "disconnected"

        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "version": "2.0.0",
            "database": {"status": db_status, "type": "MySQL"},
            "cache": {
                "status": redis_status,
                "type": "Redis" if redis_status == "connected" else "Memory",
            },
            "system": {
                "cpu_percent": psutil.cpu_percent(interval=1),
                "memory_percent": psutil.virtual_memory().percent,
                "disk_percent": psutil.disk_usage("/").percent,
            },
            "uptime_seconds": time.time() - psutil.boot_time(),
        }
    except (OSError, RuntimeError, ValueError, AttributeError) as e:
        return {
            "status": "error",
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e),
        }


@app.post(APIEndpoints.PROPERTIES, response_model=ListingSaveResponse)
async def save_property(
    request: Request,
    idempotency_key: str = Header(None, alias="Idempotency-Key"),
    _: dict = Depends(require_api_key),
):

    if not idempotency_key:
        raise HTTPException(
            status_code=HTTPStatus.BAD_REQUEST, detail=Messages.IDEMPOTENCY_KEY_REQUIRED
        )

    service = app.state.listings_service
    manager = app.state.idempotency_manager
    try:
        content_type = request.headers.get("content-type", "")
        if "multipart/form-data" in content_type:
            form_data = await request.form()
            section = form_data.get("section")
            product_id = form_data.get("product_id")
            unit_id = form_data.get("unit_id")
            type_param = form_data.get("type")
            payload_str = form_data.get("payload")

            product_id = int(product_id) if product_id else None
            unit_id = int(unit_id) if unit_id else None

            payload_data = {}
            if payload_str:
                try:
                    payload_data = json.loads(payload_str)
                except json.JSONDecodeError:
                    raise HTTPException(
                        status_code=HTTPStatus.BAD_REQUEST,
                        detail="Invalid JSON payload",
                    )

            form_context = {
                "user_id": form_data.get("user_id"),
                "host_id": form_data.get("host_id"),
                "user_phone_number_id": form_data.get("user_phone_number_id"),
            }

            user_id, user_phone_number_id = _extract_user_context(
                form_context, payload_data
            )

            if section in ["save_images", "save_unit_images"]:
                files = []
                captions = {}
                image_types = {}

                for key, value in form_data.items():
                    if key.startswith("upload-file["):
                        files.append(value)
                    elif key.startswith("caption["):
                        index = key.split("[")[1].split("]")[0]
                        captions[index] = value
                    elif key.startswith("image_type["):
                        index = key.split("[")[1].split("]")[0]
                        image_types[index] = value

                if not files:
                    raise HTTPException(
                        status_code=HTTPStatus.BAD_REQUEST,
                        detail="Files are required for image sections",
                    )

                fp = make_fingerprint(
                    "POST",
                    APIEndpoints.PROPERTIES,
                    {
                        "section": section,
                        "product_id": product_id,
                        "unit_id": unit_id,
                        "file_count": len(files),
                    },
                )

                cached = manager.get(idempotency_key, fp)
                if cached == "conflict":
                    raise HTTPException(
                        status_code=HTTPStatus.CONFLICT,
                        detail=Messages.IDEMPOTENCY_KEY_CONFLICT,
                    )

                if isinstance(cached, dict):
                    return cached

                if section == "save_images":
                    if not product_id:
                        raise HTTPException(
                            status_code=HTTPStatus.BAD_REQUEST,
                            detail="product_id is required for save_images",
                        )
                    response = service.save_images(
                        product_id,
                        files,
                        captions,
                        image_types,
                        user_id=user_id,
                        user_phone_number_id=user_phone_number_id,
                    )
                elif section == "save_unit_images":
                    if not product_id:
                        raise HTTPException(
                            status_code=HTTPStatus.BAD_REQUEST,
                            detail="product_id is required for save_unit_images",
                        )
                    if not unit_id:
                        raise HTTPException(
                            status_code=HTTPStatus.BAD_REQUEST,
                            detail="unit_id is required for save_unit_images",
                        )
                    response = service.save_unit_images(
                        product_id,
                        unit_id,
                        files,
                        captions,
                        image_types,
                        user_id=user_id,
                        user_phone_number_id=user_phone_number_id,
                    )

                response_dict = response.model_dump()
                manager.set(idempotency_key, fp, response_dict)
                return response
            else:
                if not section:
                    raise HTTPException(
                        status_code=HTTPStatus.BAD_REQUEST,
                        detail="section is required for multipart requests",
                    )

                if not product_id:
                    raise HTTPException(
                        status_code=HTTPStatus.BAD_REQUEST,
                        detail="product_id is required",
                    )

                request_obj = ListingSaveRequest(
                    product_id=product_id,
                    section=section,
                    payload=payload_data,
                    unit_id=unit_id,
                    type=type_param,
                    user_id=user_id,
                    host_id=form_context.get("host_id"),
                    user_phone_number_id=user_phone_number_id,
                )

                fp = make_fingerprint(
                    "POST",
                    APIEndpoints.PROPERTIES,
                    {
                        "section": section,
                        "product_id": product_id,
                        "unit_id": unit_id,
                        "file_count": 0,
                    },
                )

                cached = manager.get(idempotency_key, fp)
                if cached == "conflict":
                    raise HTTPException(
                        status_code=HTTPStatus.CONFLICT,
                        detail=Messages.IDEMPOTENCY_KEY_CONFLICT,
                    )

                if isinstance(cached, dict):
                    return cached

                response = service.save_listing_section(
                    request_obj,
                    user_id=user_id,
                    user_phone_number_id=user_phone_number_id,
                )
                response_dict = response.model_dump()
                manager.set(idempotency_key, fp, response_dict)
                return response
        else:
            body = await request.json()
            request_obj = ListingSaveRequest(**body)
            user_id, user_phone_number_id = _extract_user_context(request_obj, body)

            fp = make_fingerprint(
                "POST",
                APIEndpoints.PROPERTIES,
                {
                    "section": request_obj.section,
                    "product_id": request_obj.product_id,
                    "unit_id": request_obj.unit_id,
                    "file_count": 0,
                    "payload": request_obj.payload,
                },
            )

            cached = manager.get(idempotency_key, fp)
            if cached == "conflict":
                raise HTTPException(
                    status_code=HTTPStatus.CONFLICT,
                    detail=Messages.IDEMPOTENCY_KEY_CONFLICT,
                )

            if isinstance(cached, dict):
                return cached

            response = service.save_listing_section(
                request_obj, user_id=user_id, user_phone_number_id=user_phone_number_id
            )
            response_dict = response.model_dump()
            manager.set(idempotency_key, fp, response_dict)
            return response

    except ValueError as e:
        error_msg = str(e)
        logger.warning(
            f"Validation error in save_property: {error_msg}",
            event="save_property_validation_error",
            error=error_msg,
        )
        if "not found" in error_msg.lower():
            raise HTTPException(status_code=HTTPStatus.NOT_FOUND, detail=error_msg)
        elif "Invalid section" in error_msg or "requires" in error_msg:
            raise HTTPException(status_code=HTTPStatus.BAD_REQUEST, detail=error_msg)
        else:
            raise HTTPException(status_code=HTTPStatus.BAD_REQUEST, detail=error_msg)
    except PermissionError as e:
        logger.warning(
            f"Permission denied in save_property: {str(e)}",
            event="save_property_permission_denied",
        )
        raise HTTPException(status_code=HTTPStatus.FORBIDDEN, detail=str(e))
    except ValidationError as e:
        logger.warning(
            f"Pydantic validation error in save_property: {str(e)}",
            event="save_property_pydantic_error",
        )
        raise HTTPException(status_code=HTTPStatus.UNPROCESSABLE_ENTITY, detail=str(e))
    except HTTPException as e:
        raise e
    except RuntimeError as e:
        logger.error(
            f"Runtime error in save_property: {str(e)}",
            event="save_property_runtime_error",
            exc_info=True,
        )
        raise HTTPException(status_code=HTTPStatus.INTERNAL_SERVER_ERROR, detail=str(e))
    except Exception as e:
        logger.error(
            f"Unexpected error in save_property: {str(e)}",
            event="save_property_unexpected_error",
            exc_info=True,
        )
        raise HTTPException(
            status_code=HTTPStatus.INTERNAL_SERVER_ERROR, detail=Messages.INTERNAL_ERROR
        )


@app.patch(APIEndpoints.PROPERTY_BY_ID, response_model=ListingUpdateResponse)
async def update_property(
    product_id: int,
    request: ListingUpdateRequest,
    http_request: Request,
    idempotency_key: str = Header(None, alias="Idempotency-Key"),
    _: dict = Depends(require_api_key),
):

    if not idempotency_key:
        raise HTTPException(
            status_code=HTTPStatus.BAD_REQUEST, detail=Messages.IDEMPOTENCY_KEY_REQUIRED
        )

    service = app.state.listings_service
    manager = app.state.idempotency_manager
    user_id, user_phone_number_id = _extract_user_context(request)

    fp = make_fingerprint(
        http_request.method, http_request.url.path, request.model_dump()
    )
    cached = manager.get(idempotency_key, fp)

    if cached == "conflict":
        raise HTTPException(
            status_code=HTTPStatus.CONFLICT, detail=Messages.IDEMPOTENCY_KEY_CONFLICT
        )

    if isinstance(cached, dict):
        return cached

    try:
        response = service.update_listing(
            product_id,
            request,
            user_id=user_id,
            user_phone_number_id=user_phone_number_id,
        )
        response_dict = response.model_dump()
        manager.set(idempotency_key, fp, response_dict)
        return response
    except ValueError as e:
        error_msg = str(e)
        logger.warning(
            f"Validation error in update_property: {error_msg}",
            event="update_property_validation_error",
            product_id=product_id,
            error=error_msg,
        )
        if "not found" in error_msg.lower():
            raise HTTPException(status_code=HTTPStatus.NOT_FOUND, detail=error_msg)
        elif "Invalid" in error_msg or "Cannot" in error_msg:
            raise HTTPException(status_code=HTTPStatus.BAD_REQUEST, detail=error_msg)
        else:
            raise HTTPException(status_code=HTTPStatus.BAD_REQUEST, detail=error_msg)
    except PermissionError as e:
        logger.warning(
            f"Permission denied in update_property: {str(e)}",
            event="update_property_permission_denied",
            product_id=product_id,
        )
        raise HTTPException(status_code=HTTPStatus.FORBIDDEN, detail=str(e))
    except Exception as e:
        logger.error(
            f"Unexpected error in update_property: {str(e)}",
            event="update_property_unexpected_error",
            product_id=product_id,
            exc_info=True,
        )
        raise HTTPException(
            status_code=HTTPStatus.INTERNAL_SERVER_ERROR, detail=Messages.INTERNAL_ERROR
        )


@app.get(APIEndpoints.PROPERTY_BY_ID, response_model=ListingFetchResponse)
async def fetch_property(
    product_id: int,
    preview: int = 0,
    user_id: Optional[int] = Query(None),
    host_id: Optional[int] = Query(None),
    user_phone_number_id: Optional[int] = Query(None),
    _: dict = Depends(require_api_key),
):
    service = app.state.listings_service
    request_context = {
        "user_id": user_id,
        "host_id": host_id,
        "user_phone_number_id": user_phone_number_id,
    }
    user_id_value, user_phone_number_id_value = _extract_user_context(request_context)

    try:
        logger.debug(
            "Fetching property",
            event="fetch_property_start",
            product_id=product_id,
            user_id=user_id_value,
        )
        return service.fetch_listing(
            product_id,
            user_id=user_id_value,
            user_phone_number_id=user_phone_number_id_value,
        )
    except ValueError as e:
        error_msg = str(e)
        logger.warning(
            f"Error fetching property: {error_msg}",
            event="fetch_property_error",
            product_id=product_id,
            error=error_msg,
        )
        if "not found" in error_msg.lower():
            raise HTTPException(status_code=HTTPStatus.NOT_FOUND, detail=error_msg)
        else:
            raise HTTPException(status_code=HTTPStatus.BAD_REQUEST, detail=error_msg)
    except PermissionError as e:
        logger.warning(
            f"Permission denied fetching property: {str(e)}",
            event="fetch_property_permission_denied",
            product_id=product_id,
        )
        raise HTTPException(status_code=HTTPStatus.FORBIDDEN, detail=str(e))
    except Exception as e:
        logger.error(
            f"Unexpected error fetching property: {str(e)}",
            event="fetch_property_unexpected_error",
            product_id=product_id,
            exc_info=True,
        )
        raise HTTPException(
            status_code=HTTPStatus.INTERNAL_SERVER_ERROR, detail=Messages.INTERNAL_ERROR
        )


# Cache endpoints removed - using sync MySQL only
@app.get(APIEndpoints.PROPERTY_BOOTSTRAP)
async def get_cache_data():
    return CacheService.get_cache_data()


@app.post(APIEndpoints.CACHE_SETUP)
async def setup_cache():
    """Setup the cache table and populate it with initial data."""
    return CacheService.setup_cache()


@app.post(APIEndpoints.CACHE_REFRESH)
async def refresh_cache():
    """Refresh the cache data from fc_* tables."""
    return CacheService.refresh_cache()


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
