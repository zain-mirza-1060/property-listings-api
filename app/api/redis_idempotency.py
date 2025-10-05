import hashlib
import json
import logging
from typing import Any, Dict, Optional, Union

import redis

from app.core.utilities import BackoffStrategy, retry

logger = logging.getLogger(__name__)


def make_fingerprint(method: str, path: str, data: Dict) -> str:
    """Create a unique fingerprint for a request.

    Args:
        method: HTTP method (GET, POST, etc.)
        path: Request path
        data: Request data dictionary

    Returns:
        SHA256 hash of the request fingerprint
    """
    content = f"{method}:{path}:{json.dumps(data, sort_keys=True)}"
    return hashlib.sha256(content.encode()).hexdigest()


class RedisIdempotencyManager:

    def __init__(self, redis_url: str = None, ttl_hours: int = 24):
        """Initialize Redis idempotency manager.

        Args:
            redis_url: Redis connection URL
            ttl_hours: Time-to-live for idempotency keys in hours
        """
        self.redis_url = redis_url
        self.ttl_seconds = ttl_hours * 3600
        self.redis_client = None
        self._connect()

    @retry(
        max_attempts=3,
        initial_delay=0.5,
        backoff_strategy=BackoffStrategy.EXPONENTIAL,
        retryable_exceptions=(
            ConnectionError,
            TimeoutError,
            redis.ConnectionError,
            redis.TimeoutError,
        ),
        log_retries=True,
    )
    def _connect(self):
        """Connect to Redis with automatic retry on connection failures.

        Retry Logic:
        - Max 3 attempts
        - Exponential backoff (0.5s, 1s, 2s)
        - Retries on: ConnectionError, TimeoutError, redis.ConnectionError
        """
        logger.info(f"Attempting Redis connection to: {self.redis_url}")

        # Parse URL for detailed logging
        try:
            from urllib.parse import urlparse

            parsed = urlparse(self.redis_url)
            logger.info(
                f"Redis host: {parsed.hostname}, port: {parsed.port}, db: {parsed.path.lstrip('/') or '0'}"
            )
        except Exception:
            pass  # Don't fail if URL parsing fails

        try:
            self.redis_client = redis.from_url(self.redis_url, decode_responses=True)
            self.redis_client.ping()
            logger.info(f"Successfully connected to Redis at {self.redis_url}")
        except Exception as e:
            logger.error(f"Failed to connect to Redis at {self.redis_url}")
            logger.error(f"Redis connection error: {e}")
            logger.error(f"Error type: {type(e).__name__}")
            raise ConnectionError(f"Redis connection failed: {e}")

    def _ensure_connection(self):
        if not self.redis_client:
            self._connect()
        try:
            self.redis_client.ping()
        except Exception:
            logger.warning("Redis connection lost, reconnecting...")
            self._connect()

    def _make_key(self, idempotency_key: str, fingerprint: str) -> str:
        return f"idempotency:{idempotency_key}:{fingerprint}"

    def _make_conflict_key(self, idempotency_key: str) -> str:
        return f"idempotency_conflict:{idempotency_key}"

    def _make_serializable(self, obj):
        """Convert objects to JSON-serializable format."""
        if isinstance(obj, dict):
            return {key: self._make_serializable(value) for key, value in obj.items()}
        elif isinstance(obj, list):
            return [self._make_serializable(item) for item in obj]
        elif hasattr(obj, "isoformat"):
            return obj.isoformat()
        else:
            return obj

    def get(
        self, idempotency_key: str, fingerprint: str
    ) -> Union[Optional[Dict[str, Any]], str]:
        self._ensure_connection()

        try:
            conflict_key = self._make_conflict_key(idempotency_key)
            if self.redis_client.exists(conflict_key):
                return "conflict"

            try:
                pattern = f"idempotency:{idempotency_key}:*"
                existing_keys = self.redis_client.keys(pattern)
                if existing_keys:
                    for key in existing_keys:
                        if not key.endswith(f":{fingerprint}"):
                            self.mark_conflict(idempotency_key)
                            return "conflict"
            except Exception as e:
                logger.error(f"Error checking for existing keys: {e}")

            # Get cached response
            key = self._make_key(idempotency_key, fingerprint)
            cached_data = self.redis_client.get(key)

            if cached_data and cached_data.strip():
                response_data = json.loads(cached_data)
                logger.info(f"Cache hit for idempotency key: {idempotency_key}")
                return response_data

            return None

        except Exception as e:
            logger.error(f"Error getting from Redis: {e}")
            return None

    def set(
        self, idempotency_key: str, fingerprint: str, response_data: Dict[str, Any]
    ) -> bool:
        self._ensure_connection()

        try:
            # Check if this idempotency key was used with different fingerprint
            conflict_key = self._make_conflict_key(idempotency_key)
            if self.redis_client.exists(conflict_key):
                logger.warning(
                    f"Idempotency key {idempotency_key} already marked as conflict"
                )
                return False

            key = self._make_key(idempotency_key, fingerprint)
            serializable_data = self._make_serializable(response_data)
            response_json = json.dumps(serializable_data)

            self.redis_client.setex(key, self.ttl_seconds, response_json)

            logger.info(f"Cached response for idempotency key: {idempotency_key}")
            return True

        except Exception as e:
            logger.error(f"Error setting in Redis: {e}")
            return False

    def mark_conflict(self, idempotency_key: str) -> bool:
        self._ensure_connection()

        try:
            conflict_key = self._make_conflict_key(idempotency_key)
            self.redis_client.setex(conflict_key, self.ttl_seconds, "1")
            logger.warning(f"Marked idempotency key as conflict: {idempotency_key}")
            return True
        except Exception as e:
            logger.error(f"Error marking conflict in Redis: {e}")
            return False

    def cleanup_expired(self) -> int:
        self._ensure_connection()

        try:
            pattern = "idempotency:*"
            keys = self.redis_client.keys(pattern)

            cleaned = 0
            for key in keys:
                if self.redis_client.ttl(key) == -1:  # No expiration set
                    self.redis_client.delete(key)
                    cleaned += 1

            logger.info(f"Cleaned up {cleaned} expired idempotency keys")
            return cleaned
        except Exception as e:
            logger.error(f"Error cleaning up Redis: {e}")
            return 0

    def get_stats(self) -> Dict[str, Any]:

        self._ensure_connection()

        try:
            pattern = "idempotency:*"
            keys = self.redis_client.keys(pattern)

            conflict_pattern = "idempotency_conflict:*"
            conflict_keys = self.redis_client.keys(conflict_pattern)

            return {
                "total_keys": len(keys),
                "conflict_keys": len(conflict_keys),
                "redis_memory_usage": self.redis_client.memory_usage("idempotency:*"),
                "redis_info": self.redis_client.info("memory"),
            }
        except Exception as e:
            logger.error(f"Error getting Redis stats: {e}")
            return {"error": str(e)}
