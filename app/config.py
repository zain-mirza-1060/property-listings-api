"""Configuration Management Module.

This module implements the Configuration Management SOP using AWS SSM Parameter Store.

Features:
- Centralized configuration management via Parameter Store
- Standardized configuration schema with Pydantic
- Environment-specific configuration loading
- Secure access with IAM role integration
- Health-check validation for config accessibility
- Fallback to environment variables for local development

Parameter Store Structure:
    /cuddlynest/api/{environment}/stays-accesskeys

    Example paths:
    - /cuddlynest/api/dev/stays-accesskeys
    - /cuddlynest/api/staging/stays-accesskeys
    - /cuddlynest/api/production/stays-accesskeys

Naming Convention:
    /{organization}/{service}/{environment}/{config-group}

IAM Requirements:
    - ssm:GetParameter
    - ssm:GetParameters
    - kms:Decrypt (for SecureString parameters)
"""

import json
import logging
import os
import sys
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import quote

from dotenv import load_dotenv
from pydantic import field_validator
from pydantic_settings import BaseSettings

from environments import get_environment_config

# Add environments path BEFORE importing from it
environments_path = Path(__file__).parent.parent / "environments"
sys.path.insert(0, str(environments_path))


logger = logging.getLogger(__name__)


class ConfigSource(str, Enum):
    """Enum indicating the source of configuration values."""

    PARAMETER_STORE = "parameter_store"
    ENVIRONMENT_VARIABLES = "environment_variables"
    LOCAL_DEFAULTS = "local_defaults"


@dataclass
class ConfigStatus:
    """Tracks the status and source of configuration loading."""

    source: ConfigSource
    loaded_at: datetime
    parameter_store_path: Optional[str] = None
    keys_loaded: List[str] = None
    keys_missing: List[str] = None
    error: Optional[str] = None
    is_healthy: bool = True

    def __post_init__(self):
        if self.keys_loaded is None:
            self.keys_loaded = []
        if self.keys_missing is None:
            self.keys_missing = []

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for health check responses."""
        return {
            "source": self.source.value,
            "loaded_at": self.loaded_at.isoformat(),
            "parameter_store_path": self.parameter_store_path,
            "keys_loaded_count": len(self.keys_loaded),
            "keys_missing_count": len(self.keys_missing),
            "keys_missing": self.keys_missing if self.keys_missing else None,
            "error": self.error,
            "is_healthy": self.is_healthy,
        }


# Global config status tracker (using list for mutable container to avoid global statement)
_config_status_holder: List[Optional[ConfigStatus]] = [None]


def get_config_status() -> Optional[ConfigStatus]:
    """Get the current configuration status."""
    return _config_status_holder[0]


def _set_config_status(status: ConfigStatus) -> None:
    """Set the configuration status."""
    _config_status_holder[0] = status


def validate_config_health() -> Dict[str, Any]:
    """Validate that configuration is accessible and healthy.

    Returns a health check result dictionary.
    """
    status = get_config_status()
    if status is None:
        return {
            "status": "unknown",
            "message": "Configuration not yet loaded",
            "is_healthy": False,
        }

    result = {
        "status": "healthy" if status.is_healthy else "degraded",
        "source": status.source.value,
        "loaded_at": status.loaded_at.isoformat(),
        "is_healthy": status.is_healthy,
    }

    if status.parameter_store_path:
        result["parameter_store_path"] = status.parameter_store_path

    if status.keys_missing:
        result["warnings"] = {
            "missing_keys": status.keys_missing,
            "message": f"{len(status.keys_missing)} expected keys not found in Parameter Store",
        }

    if status.error:
        result["error"] = status.error
        result["status"] = "degraded"

    return result


try:
    from cuddly_nest_utils.config.parameter_store_client import ParameterStoreClient
except ImportError:
    ParameterStoreClient = None
    logger.warning(
        "ParameterStoreClient not available - using local environment variables"
    )
load_dotenv()


class Settings(BaseSettings):
    def __init__(self, **kwargs):
        self._load_environment_defaults()
        super().__init__(**kwargs)

    def _load_environment_defaults(self):
        env = os.getenv("ENV", "local")
        env_config = get_environment_config(env)
        for key, value in env_config.items():
            if value is not None and key not in os.environ:
                if isinstance(value, list):
                    os.environ[key] = json.dumps(value)
                else:
                    os.environ[key] = str(value)

    APP_NAME: str
    ENV: str
    DEBUG: bool
    LOG_LEVEL: str
    API_V1_PREFIX: str = "/v1"
    API_TITLE: str = "List Your Property API"
    API_DESCRIPTION: str = "A service for managing properties"
    API_VERSION: str = "1.0.0"
    DB_ENV: str
    MYSQL_DB_HOST: str
    MYSQL_DB_PORT: int
    MYSQL_DB_NAME: str
    MYSQL_DB_USERNAME: str
    MYSQL_DB_PASSWORD: str = ""

    @field_validator("MYSQL_DB_PASSWORD", mode="before")
    @classmethod
    def encode_password(cls, v):
        if v is None:
            return v
        return quote(v)

    REDIS_URL: str
    USE_FAKE_REPO: bool
    IDEMPOTENCY_BACKEND: str
    DEV_API_KEY: str
    STAGING_API_KEY: str = ""
    PRODUCTION_API_KEY: str = ""
    CACHE_TTL: int
    CACHE_MAX_SIZE: int
    GEOLOCATION_API_URL: str
    RESERVATION_REDIS_KEY_EXPIRE_TIME: int
    CHILD_AGES_ENABLED: bool
    ES_HOST_V7: str = ""
    ALLOWED_CORS_ORIGINS: list

    @property
    def database_url(self) -> str:
        return f"mysql+pymysql://{self.MYSQL_DB_USERNAME}:{self.MYSQL_DB_PASSWORD}@{self.MYSQL_DB_HOST}:{self.MYSQL_DB_PORT}/{self.MYSQL_DB_NAME}"

    model_config = {
        "env_file": ".env",
        "case_sensitive": True,
        "extra": "ignore",
        "env_prefix": "",
        "env_ignore_empty": True,
    }


# Standard Parameter Store configuration
PARAMETER_STORE_PATH_TEMPLATE = "/cuddlynest/api/{env}/stays-accesskeys"

# Parameter mapping: maps Parameter Store keys to Settings field names
PARAMETER_MAPPING = {
    # MySQL Database mapping (ALL connection details)
    "MYSQL_DB_HOST": "MYSQL_DB_HOST",
    "MYSQL_DB_PORT": "MYSQL_DB_PORT",
    "MYSQL_DB_USERNAME": "MYSQL_DB_USERNAME",
    "MYSQL_DB_PASSWORD": os.environ.get("MYSQL_DB_PASSWORD", ""),
    "MYSQL_DB_NAME": "MYSQL_DB_NAME",
    # Redis mapping (ALL connection details)
    "REDIS_URL": "REDIS_URL",
    # API Keys (all environments)
    "dev_api_key": "DEV_API_KEY",
    "staging_api_key": os.environ.get("STAGING_API_KEY", ""),
    "production_api_key": os.environ.get("PRODUCTION_API_KEY", ""),
    # Elasticsearch
    "ES_HOST_V7": "ES_HOST_V7",
}


def _extract_raw_value(response: Any) -> Optional[str]:
    """Extract raw value from Parameter Store response."""
    if isinstance(response, dict):
        if "Value" in response:
            return response["Value"]
        if "Parameter" in response and isinstance(response["Parameter"], dict):
            return response["Parameter"].get("Value")
    elif isinstance(response, str):
        return response
    return None


def _build_overrides(parsed_config: Dict[str, Any]) -> tuple[Dict, list, list]:
    """Build overrides dict and track loaded/missing keys."""
    overrides: Dict[str, Any] = {}
    keys_loaded: list = []
    keys_missing: list = []

    for param_store_key, config_key in PARAMETER_MAPPING.items():
        if param_store_key in parsed_config:
            overrides[config_key] = parsed_config[param_store_key]
            keys_loaded.append(param_store_key)
        else:
            keys_missing.append(param_store_key)

    return overrides, keys_loaded, keys_missing


def _create_fallback_status(
    parameter_path: str, error: Optional[str] = None
) -> ConfigStatus:
    """Create a fallback ConfigStatus for environment variables."""
    return ConfigStatus(
        source=ConfigSource.ENVIRONMENT_VARIABLES,
        loaded_at=datetime.utcnow(),
        parameter_store_path=parameter_path,
        error=error,
        is_healthy=True,
    )


def _load_from_parameter_store(
    env: str, base_settings: Settings
) -> tuple[Settings, ConfigStatus]:
    """Load configuration from AWS SSM Parameter Store.

    Args:
        env: Environment name (dev, staging, production)
        base_settings: Base settings with defaults

    Returns:
        Tuple of (updated_settings, config_status)
    """
    parameter_path = PARAMETER_STORE_PATH_TEMPLATE.format(env=env)

    if ParameterStoreClient is None:
        status = _create_fallback_status(
            parameter_path, "ParameterStoreClient not available"
        )
        _set_config_status(status)
        logger.warning(
            "ParameterStoreClient not available - using environment variables"
        )
        return base_settings, status

    try:
        logger.info(
            "Loading configuration from Parameter Store path %s", parameter_path
        )
        response = ParameterStoreClient().get_parameter(
            parameter_path, with_decryption=False
        )
        raw_value = _extract_raw_value(response)

        if not raw_value:
            status = _create_fallback_status(
                parameter_path, "Parameter Store returned empty payload"
            )
            _set_config_status(status)
            logger.warning(
                "Parameter Store returned empty payload for %s", parameter_path
            )
            return base_settings, status

        parsed_config = json.loads(raw_value)
        logger.info("Loaded %d parameters from Parameter Store", len(parsed_config))

        overrides, keys_loaded, keys_missing = _build_overrides(parsed_config)

        if keys_missing:
            logger.info(
                "Parameter Store payload missing %d expected keys: %s",
                len(keys_missing),
                ", ".join(sorted(keys_missing)),
            )

        if overrides:
            logger.info(
                "Applying %d overrides from Parameter Store for keys: %s",
                len(overrides),
                ", ".join(sorted(overrides.keys())),
            )
            status = ConfigStatus(
                source=ConfigSource.PARAMETER_STORE,
                loaded_at=datetime.utcnow(),
                parameter_store_path=parameter_path,
                keys_loaded=keys_loaded,
                keys_missing=keys_missing,
                is_healthy=True,
            )
            _set_config_status(status)
            return base_settings.model_copy(update=overrides), status

        logger.info(
            "Parameter Store payload contained no recognized keys; using defaults"
        )
        status = ConfigStatus(
            source=ConfigSource.ENVIRONMENT_VARIABLES,
            loaded_at=datetime.utcnow(),
            parameter_store_path=parameter_path,
            keys_missing=list(PARAMETER_MAPPING.keys()),
            error="No recognized keys in Parameter Store payload",
            is_healthy=True,
        )
        _set_config_status(status)
        return base_settings, status

    except (json.JSONDecodeError, KeyError, TypeError, ValueError, OSError) as e:
        logger.warning("Failed to load from Parameter Store (%s). Using defaults.", e)
        status = _create_fallback_status(
            parameter_path, f"Failed to load from Parameter Store: {e}"
        )
        _set_config_status(status)
        return base_settings, status


@lru_cache()
def get_settings() -> Settings:
    """Get application settings with Parameter Store integration.

    Configuration Loading Priority:
    1. AWS SSM Parameter Store (for non-local environments)
    2. Environment variables
    3. Default values from environments.py

    Returns:
        Settings object with configuration values
    """
    current_env = (os.getenv("ENV") or "local").lower()
    base_settings = Settings()

    if current_env == "local":
        logger.info("Using local environment - skipping Parameter Store")
        _set_config_status(
            ConfigStatus(
                source=ConfigSource.LOCAL_DEFAULTS,
                loaded_at=datetime.utcnow(),
                is_healthy=True,
            )
        )
        return base_settings

    # Load from Parameter Store for non-local environments
    updated_settings, _ = _load_from_parameter_store(current_env, base_settings)
    return updated_settings


def reload_settings() -> Settings:
    """Force reload settings from Parameter Store.

    This clears the LRU cache and reloads configuration.
    Useful for dynamic configuration updates.

    Returns:
        Freshly loaded Settings object
    """
    get_settings.cache_clear()
    return get_settings()


settings: Settings = get_settings()
