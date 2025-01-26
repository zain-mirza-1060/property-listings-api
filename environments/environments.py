# Environment Configuration
# This file provides environment variables for all services across different environments

import os
from typing import Any, Dict


def get_environment_config(env: str = None) -> Dict[str, Any]:
    """Get environment-specific configuration based on the ENV variable.

    Falls back to 'local' if no environment is specified.
    """
    if env is None:
        env = os.getenv("ENV", "local")

    configs = {
        "local": {
            # Application Configuration
            "APP_NAME": "LNP API",
            "ENV": "local",
            "DEBUG": True,
            "LOG_LEVEL": "INFO",
            # Database Environment
            "DB_ENV": "local",
            # Database Configuration (Local)
            "MYSQL_DB_HOST": "localhost",
            "MYSQL_DB_PORT": 3306,
            "MYSQL_DB_NAME": "lyp_test_db",
            "MYSQL_DB_USERNAME": "root",
            "MYSQL_DB_PASSWORD": "",
            # Redis Configuration (Local)
            "REDIS_URL": "redis://localhost:6379/0",
            # Repository Configuration
            "USE_FAKE_REPO": False,
            # Idempotency Configuration
            "IDEMPOTENCY_BACKEND": "memory",
            # API Keys
            "DEV_API_KEY": os.environ.get("X_API_KEY", ""),
            "STAGING_API_KEY": "",
            "PRODUCTION_API_KEY": "",
            # Cache Configuration
            "CACHE_TTL": 3600,
            "CACHE_MAX_SIZE": 1000,
            # External Services
            "GEOLOCATION_API_URL": "https://ipapi.co",
            "RESERVATION_REDIS_KEY_EXPIRE_TIME": 3600,
            "CHILD_AGES_ENABLED": False,
            # CORS Configuration
            "ALLOWED_CORS_ORIGINS": [
                "http://local.cuddlynest.com",
                "http://localhost:3000",
                "http://localhost:3001",
                "http://localhost:8000",
            ],
            # Bitbucket Credentials for Private Repository Access
            "CN_REPO_USERNAME": "",
            "CN_REPO_PASSWORD": "",
            "BB_USER": "",
            "BB_APP_PASSWORD": "",
        },
        "dev": {
            # Application Configuration
            "APP_NAME": "LNP API",
            "ENV": "dev",
            "DEBUG": True,
            "LOG_LEVEL": "INFO",
            # Database Environment
            "DB_ENV": "dev",
            # Database Configuration (Dev)
            "MYSQL_DB_HOST": "staging-mysqldb.cuddlynest.com",
            "MYSQL_DB_PORT": 3306,
            "MYSQL_DB_NAME": "cuddlynest_production",
            "MYSQL_DB_USERNAME": "staging_mysql",
            "MYSQL_DB_PASSWORD": os.environ.get("MYSQL_DB_PASSWORD_2", ""),
            # Redis Configuration (Dev)
            "REDIS_URL": "rediss://staging-stays-team-3f7lwa.serverless.euc1.cache.amazonaws.com:6379/0",
            # Repository Configuration
            "USE_FAKE_REPO": False,
            # Idempotency Configuration
            "IDEMPOTENCY_BACKEND": "redis",
            # API Keys
            "DEV_API_KEY": os.environ.get("DEV_API_KEY_3", ""),
            "STAGING_API_KEY": "",
            "PRODUCTION_API_KEY": "",
            # Cache Configuration
            "CACHE_TTL": 3600,
            "CACHE_MAX_SIZE": 1000,
            # Elasticsearch Configuration (Dev)
            "ES_HOST_V7": "https://vpc-stag-rand-cluster-new-v4h2bubyoxylbuz4my5j2xzxdm.eu-central-1.es.amazonaws.com",
            # External Services
            "GEOLOCATION_API_URL": "https://ipapi.co",
            "RESERVATION_REDIS_KEY_EXPIRE_TIME": 3600,
            "CHILD_AGES_ENABLED": False,
            # CORS Configuration
            "ALLOWED_CORS_ORIGINS": [
                "http://local.cuddlynest.com",
                "http://localhost:3000",
                "http://localhost:3001",
                "https://dev.cuddlynest.com",
                "https://front.cuddlynest.com",
                "https://feature.cuddlynest.com",
                "https://dev-flights.cuddlynest.com",
                "https://staging-flights.cuddlynest.com",
            ],
            # Bitbucket Credentials for Private Repository Access
            "CN_REPO_USERNAME": "",
            "CN_REPO_PASSWORD": "",
            "BB_USER": "",
            "BB_APP_PASSWORD": "",
        },
        "staging": {
            # Application Configuration
            "APP_NAME": "LNP API",
            "ENV": "staging",
            "DEBUG": False,
            "LOG_LEVEL": "INFO",
            # Database Environment
            "DB_ENV": "staging",
            # Database Configuration (Staging)
            "MYSQL_DB_HOST": "staging-mysqldb.cuddlynest.com",
            "MYSQL_DB_PORT": 3306,
            "MYSQL_DB_NAME": "cuddlynest_production",
            "MYSQL_DB_USERNAME": "staging_mysql",
            "MYSQL_DB_PASSWORD": os.environ.get("MYSQL_DB_PASSWORD_2", ""),
            # Redis Configuration (Staging)
            "REDIS_URL": "redis://staging-redis.cuddlynest.com:6379/0",
            # Repository Configuration
            "USE_FAKE_REPO": False,
            # Idempotency Configuration
            "IDEMPOTENCY_BACKEND": "redis",
            # API Keys
            "DEV_API_KEY": os.environ.get("DEV_API_KEY_2", ""),
            "STAGING_API_KEY": os.environ.get("STAGING_API_KEY_3", ""),
            "PRODUCTION_API_KEY": "",
            # Cache Configuration
            "CACHE_TTL": 3600,
            "CACHE_MAX_SIZE": 1000,
            # Elasticsearch Configuration (Staging)
            "ES_HOST_V7": "https://vpc-stag-rand-cluster-new-v4h2bubyoxylbuz4my5j2xzxdm.eu-central-1.es.amazonaws.com",
            # External Services
            "GEOLOCATION_API_URL": "https://ipapi.co",
            "RESERVATION_REDIS_KEY_EXPIRE_TIME": 3600,
            "CHILD_AGES_ENABLED": False,
            # CORS Configuration
            "ALLOWED_CORS_ORIGINS": [
                "http://local.cuddlynest.com",
                "http://localhost:3000",
                "http://localhost:3001",
                "https://staging.cuddlynest.com",
                "https://front.cuddlynest.com",
                "https://feature.cuddlynest.com",
                "https://dev-flights.cuddlynest.com",
                "https://staging-flights.cuddlynest.com",
            ],
            # Bitbucket Credentials for Private Repository Access
            "CN_REPO_USERNAME": "",
            "CN_REPO_PASSWORD": "",
            "BB_USER": "",
            "BB_APP_PASSWORD": "",
        },
        "production": {
            # Application Configuration
            "APP_NAME": "LNP API",
            "ENV": "production",
            "DEBUG": False,
            "LOG_LEVEL": "WARNING",
            # Database Environment
            "DB_ENV": "production",
            # Database Configuration (Production)
            "MYSQL_DB_HOST": "prod-mysqldb.cuddlynest.com",
            "MYSQL_DB_PORT": 3306,
            "MYSQL_DB_NAME": "cuddlynest_production",
            "MYSQL_DB_USERNAME": "prod_mysql",
            "MYSQL_DB_PASSWORD": "",  # Should be set via environment variables
            # Redis Configuration (Production)
            "REDIS_URL": "redis://prod-redis.cuddlynest.com:6379/0",
            # Repository Configuration
            "USE_FAKE_REPO": False,
            # Idempotency Configuration
            "IDEMPOTENCY_BACKEND": "redis",
            # API Keys
            "DEV_API_KEY": os.environ.get("DEV_API_KEY", ""),
            "STAGING_API_KEY": os.environ.get("STAGING_API_KEY_2", ""),
            "PRODUCTION_API_KEY": os.environ.get("PRODUCTION_API_KEY_2", ""),
            # Cache Configuration
            "CACHE_TTL": 3600,
            "CACHE_MAX_SIZE": 1000,
            # Elasticsearch Configuration (Production)
            "ES_HOST_V7": "https://vpc-prod-cluster-new-v4h2bubyoxylbuz4my5j2xzxdm.eu-central-1.es.amazonaws.com",
            # External Services
            "GEOLOCATION_API_URL": "https://ipapi.co",
            "RESERVATION_REDIS_KEY_EXPIRE_TIME": 3600,
            "CHILD_AGES_ENABLED": True,
            # CORS Configuration
            "ALLOWED_CORS_ORIGINS": [
                "https://cuddlynest.com",
                "https://www.cuddlynest.com",
                "https://front.cuddlynest.com",
                "https://flights.cuddlynest.com",
            ],
            # Bitbucket Credentials for Private Repository Access
            "CN_REPO_USERNAME": "",
            "CN_REPO_PASSWORD": "",
            "BB_USER": "",
            "BB_APP_PASSWORD": "",
        },
    }

    return configs.get(env, configs["local"])


# Legacy support - maintain backward compatibility
def get_legacy_config():
    """Legacy function to maintain backward compatibility with existing code."""
    config = get_environment_config()

    # Map new config keys to legacy names for backward compatibility
    legacy_mapping = {
        "SM_CUDDLYNEST_DB_HOST": config["MYSQL_DB_HOST"],
        "SM_CUDDLYNEST_DB_USERNAME": config["MYSQL_DB_USERNAME"],
        "SM_CUDDLYNEST_DB_PASSWORD": config["MYSQL_DB_PASSWORD"],
        "SM_CUDDLYNEST_DB_DATABASE": config["MYSQL_DB_NAME"],
    }

    # Add all config values
    legacy_mapping.update(config)

    return legacy_mapping


# For backward compatibility, export the legacy variables
_legacy_config = get_legacy_config()
locals().update(_legacy_config)
