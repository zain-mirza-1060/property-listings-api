"""Environment Configuration Module.

This module provides environment-specific configuration for all services.
"""

from .environments import get_environment_config, get_legacy_config

__all__ = ["get_environment_config", "get_legacy_config"]
