from typing import Any, Dict

from fastapi import Header, HTTPException

from app.config import settings
from app.constants import HTTPStatus, Messages


class AuthenticationService:
    """Authentication service for API key validation."""

    def __init__(self):
        self.api_keys = {}
        if settings.DEV_API_KEY:
            self.api_keys[settings.DEV_API_KEY] = {
                "name": "dev-api-key",
                "permissions": ["read", "write"],
                "rate_limit": 1000,
            }

        if settings.STAGING_API_KEY:
            self.api_keys[settings.STAGING_API_KEY] = {
                "name": "staging-api-key",
                "permissions": ["read", "write"],
                "rate_limit": 1000,
            }

        if settings.PRODUCTION_API_KEY:
            self.api_keys[settings.PRODUCTION_API_KEY] = {
                "name": "production-api-key",
                "permissions": ["read", "write"],
                "rate_limit": 10000,
            }

    def validate_api_key(self, api_key: str) -> Dict[str, Any]:
        """Validate API key and return key info.

        Args:
            api_key: The API key to validate

        Returns:
            Dictionary with key information

        Raises:
            HTTPException: If API key is invalid
        """
        if not api_key:
            raise HTTPException(
                status_code=HTTPStatus.UNAUTHORIZED,
                detail="API key is required",
                headers={"WWW-Authenticate": "ApiKey"},
            )

        if api_key not in self.api_keys:
            raise HTTPException(
                status_code=HTTPStatus.UNAUTHORIZED,
                detail=Messages.INVALID_API_KEY,
                headers={"WWW-Authenticate": "ApiKey"},
            )

        return self.api_keys[api_key]


# Global authentication service instance
auth_service = AuthenticationService()


def require_api_key(x_api_key: str = Header(None, alias="x-api-key")) -> Dict[str, Any]:
    """FastAPI dependency to validate API key."""
    return auth_service.validate_api_key(x_api_key)
