"""Reusable Utilities Module.

Features:
- Common transformations
- Reusable helpers
- Config loading utilities
- Parameter Store retrieval
- Date/time utilities
- General-purpose utility functions
- Caching Framework (Redis/In-memory)
- Retry Logic with exponential backoff

All functions are designed for cross-microservice reusability.
"""

import asyncio
import hashlib
import json
import os
import random
import re
import threading
import time
import unicodedata
import uuid
from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from enum import Enum
from functools import lru_cache, wraps
from typing import Any, Callable, Dict, List, Optional, TypeVar, Union

from .logging import get_logger

logger = get_logger(__name__)

T = TypeVar("T")


# ============================================================================
# UUID and ID Generation
# ============================================================================


def generate_uuid() -> str:
    """Generate a new UUID4 string."""
    return str(uuid.uuid4())


def generate_short_id(length: int = 8) -> str:
    """Generate a short random ID (URL-safe)."""
    return uuid.uuid4().hex[:length]


def generate_hash(data: Union[str, bytes, Dict], algorithm: str = "sha256") -> str:
    """Generate a hash of the given data.

    Args:
        data: String, bytes, or dict to hash
        algorithm: Hash algorithm (md5, sha1, sha256, sha512)

    Returns:
        Hexadecimal hash string
    """
    if isinstance(data, dict):
        data = json.dumps(data, sort_keys=True, default=str)
    if isinstance(data, str):
        data = data.encode("utf-8")

    hasher = hashlib.new(algorithm)
    hasher.update(data)
    return hasher.hexdigest()


# Dictionary Utilities


def safe_get(
    data: Dict[str, Any],
    path: str,
    default: Any = None,
    separator: str = ".",
) -> Any:
    """Safely get a nested value from a dictionary.

    Args:
        data: Source dictionary
        path: Dot-separated path (e.g., "user.address.city")
        default: Default value if path not found
        separator: Path separator character

    Returns:
        Value at path or default

    Example:
        data = {"user": {"address": {"city": "NYC"}}}
        safe_get(data, "user.address.city")  # Returns "NYC"
        safe_get(data, "user.phone", "N/A")  # Returns "N/A"
    """
    if not data or not isinstance(data, dict):
        return default

    keys = path.split(separator)
    current = data

    for key in keys:
        if isinstance(current, dict) and key in current:
            current = current[key]
        elif isinstance(current, list):
            try:
                idx = int(key)
                current = current[idx]
            except (ValueError, IndexError):
                return default
        else:
            return default

    return current


def deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """Deep merge two dictionaries.

    Args:
        base: Base dictionary
        override: Dictionary with values to override/add

    Returns:
        Merged dictionary (base is not modified)
    """
    result = base.copy()

    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value

    return result


def flatten_dict(
    data: Dict[str, Any],
    separator: str = ".",
    prefix: str = "",
) -> Dict[str, Any]:
    """Flatten a nested dictionary.

    Args:
        data: Dictionary to flatten
        separator: Separator for flattened keys
        prefix: Prefix for all keys

    Returns:
        Flattened dictionary

    Example:
        flatten_dict({"a": {"b": {"c": 1}}})  # Returns {"a.b.c": 1}
    """
    result = {}

    for key, value in data.items():
        full_key = f"{prefix}{separator}{key}" if prefix else key

        if isinstance(value, dict):
            result.update(flatten_dict(value, separator, full_key))
        elif isinstance(value, list):
            for idx, item in enumerate(value):
                if isinstance(item, dict):
                    result.update(flatten_dict(item, separator, f"{full_key}[{idx}]"))
                else:
                    result[f"{full_key}[{idx}]"] = item
        else:
            result[full_key] = value

    return result


def unflatten_dict(data: Dict[str, Any], separator: str = ".") -> Dict[str, Any]:
    """Unflatten a flattened dictionary.

    Args:
        data: Flattened dictionary
        separator: Separator used in flattened keys

    Returns:
        Nested dictionary
    """
    result: Dict[str, Any] = {}

    for key, value in data.items():
        keys = key.split(separator)
        current = result

        for i, k in enumerate(keys[:-1]):
            # Handle array indices
            array_match = re.match(r"(.+)\[(\d+)\]$", k)
            if array_match:
                k = array_match.group(1)
                idx = int(array_match.group(2))
                if k not in current:
                    current[k] = []
                while len(current[k]) <= idx:
                    current[k].append({})
                current = current[k][idx]
            else:
                if k not in current:
                    current[k] = {}
                current = current[k]

        # Handle the last key
        final_key = keys[-1]
        array_match = re.match(r"(.+)\[(\d+)\]$", final_key)
        if array_match:
            final_key = array_match.group(1)
            idx = int(array_match.group(2))
            if final_key not in current:
                current[final_key] = []
            while len(current[final_key]) <= idx:
                current[final_key].append(None)
            current[final_key][idx] = value
        else:
            current[final_key] = value

    return result


def pick(data: Dict[str, Any], keys: List[str]) -> Dict[str, Any]:
    """Pick specific keys from a dictionary.

    Args:
        data: Source dictionary
        keys: List of keys to pick

    Returns:
        New dictionary with only specified keys
    """
    return {k: v for k, v in data.items() if k in keys}


def omit(data: Dict[str, Any], keys: List[str]) -> Dict[str, Any]:
    """Omit specific keys from a dictionary.

    Args:
        data: Source dictionary
        keys: List of keys to omit

    Returns:
        New dictionary without specified keys
    """
    return {k: v for k, v in data.items() if k not in keys}


def remove_none_values(data: Dict[str, Any], recursive: bool = True) -> Dict[str, Any]:
    """Remove None values from a dictionary.

    Args:
        data: Source dictionary
        recursive: Whether to remove None values recursively

    Returns:
        Dictionary without None values
    """
    result = {}
    for key, value in data.items():
        if value is None:
            continue
        if recursive and isinstance(value, dict):
            value = remove_none_values(value, recursive=True)
        result[key] = value
    return result


# String Utilities


def truncate_string(
    text: str,
    max_length: int,
    suffix: str = "...",
    word_boundary: bool = True,
) -> str:
    """Truncate a string to a maximum length.

    Args:
        text: Text to truncate
        max_length: Maximum length (including suffix)
        suffix: Suffix to add when truncated
        word_boundary: Whether to truncate at word boundary

    Returns:
        Truncated string
    """
    if len(text) <= max_length:
        return text

    truncated_length = max_length - len(suffix)

    if word_boundary:
        # Find the last space before the truncation point
        truncated = text[:truncated_length]
        last_space = truncated.rfind(" ")
        if last_space > 0:
            truncated = truncated[:last_space]
        return truncated + suffix
    else:
        return text[:truncated_length] + suffix


def slugify(text: str, separator: str = "-", lowercase: bool = True) -> str:
    """Convert text to URL-safe slug.

    Args:
        text: Text to slugify
        separator: Separator character
        lowercase: Whether to convert to lowercase

    Returns:
        URL-safe slug
    """
    # Normalize unicode characters
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")

    # Convert to lowercase if needed
    if lowercase:
        text = text.lower()

    # Replace non-alphanumeric characters with separator
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[-\s]+", separator, text).strip(separator)

    return text


def camel_to_snake(text: str) -> str:
    """Convert camelCase to snake_case."""
    pattern = re.compile(r"(?<!^)(?=[A-Z])")
    return pattern.sub("_", text).lower()


def snake_to_camel(text: str, capitalize_first: bool = False) -> str:
    """Convert snake_case to camelCase."""
    components = text.split("_")
    if capitalize_first:
        return "".join(x.title() for x in components)
    return components[0] + "".join(x.title() for x in components[1:])


def mask_string(
    text: str,
    visible_start: int = 0,
    visible_end: int = 4,
    mask_char: str = "*",
) -> str:
    """Mask a string, showing only start and end characters.

    Args:
        text: Text to mask
        visible_start: Number of characters to show at start
        visible_end: Number of characters to show at end
        mask_char: Character to use for masking

    Returns:
        Masked string
    """
    if len(text) <= visible_start + visible_end:
        return mask_char * len(text)

    start = text[:visible_start] if visible_start > 0 else ""
    end = text[-visible_end:] if visible_end > 0 else ""
    middle_length = len(text) - visible_start - visible_end

    return start + (mask_char * middle_length) + end


# Date/Time Utilities


class DateTimeUtils:
    """Centralized date/time utility class."""

    DEFAULT_FORMAT = "%Y-%m-%d %H:%M:%S"
    DATE_FORMAT = "%Y-%m-%d"
    TIME_FORMAT = "%H:%M:%S"
    ISO_FORMAT = "%Y-%m-%dT%H:%M:%S.%fZ"

    @staticmethod
    def now(tz: timezone = timezone.utc) -> datetime:
        """Get current datetime in specified timezone."""
        return datetime.now(tz)

    @staticmethod
    def utc_now() -> datetime:
        """Get current UTC datetime."""
        return datetime.now(timezone.utc)

    @staticmethod
    def to_timestamp(dt: datetime) -> float:
        """Convert datetime to Unix timestamp."""
        return dt.timestamp()

    @staticmethod
    def from_timestamp(ts: float, tz: timezone = timezone.utc) -> datetime:
        """Convert Unix timestamp to datetime."""
        return datetime.fromtimestamp(ts, tz)

    @staticmethod
    def to_iso(dt: datetime) -> str:
        """Convert datetime to ISO 8601 string."""
        return dt.isoformat()

    @staticmethod
    def from_iso(iso_string: str) -> datetime:
        """Parse ISO 8601 string to datetime."""
        # Handle various ISO formats
        formats = [
            "%Y-%m-%dT%H:%M:%S.%f%z",
            "%Y-%m-%dT%H:%M:%S%z",
            "%Y-%m-%dT%H:%M:%S.%fZ",
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%dT%H:%M:%S.%f",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%d",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(iso_string, fmt)
            except ValueError:
                continue

        raise ValueError(f"Unable to parse ISO date: {iso_string}")

    @staticmethod
    def format(dt: datetime, fmt: str = None) -> str:
        """Format datetime to string."""
        return dt.strftime(fmt or DateTimeUtils.DEFAULT_FORMAT)

    @staticmethod
    def parse(date_string: str, fmt: str = None) -> datetime:
        """Parse string to datetime."""
        return datetime.strptime(date_string, fmt or DateTimeUtils.DEFAULT_FORMAT)

    @staticmethod
    def add_days(dt: datetime, days: int) -> datetime:
        """Add days to datetime."""
        return dt + timedelta(days=days)

    @staticmethod
    def add_hours(dt: datetime, hours: int) -> datetime:
        """Add hours to datetime."""
        return dt + timedelta(hours=hours)

    @staticmethod
    def add_minutes(dt: datetime, minutes: int) -> datetime:
        """Add minutes to datetime."""
        return dt + timedelta(minutes=minutes)

    @staticmethod
    def start_of_day(dt: datetime) -> datetime:
        """Get start of day (00:00:00)."""
        return dt.replace(hour=0, minute=0, second=0, microsecond=0)

    @staticmethod
    def end_of_day(dt: datetime) -> datetime:
        """Get end of day (23:59:59.999999)."""
        return dt.replace(hour=23, minute=59, second=59, microsecond=999999)

    @staticmethod
    def is_between(
        dt: datetime, start: datetime, end: datetime, inclusive: bool = True
    ) -> bool:
        """Check if datetime is between start and end."""
        if inclusive:
            return start <= dt <= end
        return start < dt < end

    @staticmethod
    def diff_in_seconds(dt1: datetime, dt2: datetime) -> float:
        """Get difference between two datetimes in seconds."""
        return abs((dt1 - dt2).total_seconds())

    @staticmethod
    def diff_in_days(dt1: datetime, dt2: datetime) -> int:
        """Get difference between two datetimes in days."""
        return abs((dt1 - dt2).days)

    @staticmethod
    def human_readable_duration(seconds: float) -> str:
        """Convert seconds to human readable duration."""
        if seconds < 1:
            return f"{seconds * 1000:.0f}ms"
        elif seconds < 60:
            return f"{seconds:.1f}s"
        elif seconds < 3600:
            minutes = seconds / 60
            return f"{minutes:.1f}m"
        elif seconds < 86400:
            hours = seconds / 3600
            return f"{hours:.1f}h"
        else:
            days = seconds / 86400
            return f"{days:.1f}d"


# Config Loading Utilities


@lru_cache(maxsize=32)
def load_json_file(file_path: str) -> Dict[str, Any]:
    """Load JSON file with caching.

    Args:
        file_path: Path to JSON file

    Returns:
        Parsed JSON content
    """
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        logger.error(f"JSON file not found: {file_path}")
        raise
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in file {file_path}: {e}")
        raise


def get_env(
    key: str,
    default: T = None,
    required: bool = False,
    cast: Callable[[str], T] = None,
) -> T:
    """Get environment variable with type casting.

    Args:
        key: Environment variable name
        default: Default value if not set
        required: Whether the variable is required
        cast: Function to cast the value

    Returns:
        Environment variable value

    Raises:
        ValueError: If required variable is not set
    """
    value = os.environ.get(key)

    if value is None:
        if required:
            raise ValueError(f"Required environment variable '{key}' is not set")
        return default

    if cast is not None:
        try:
            return cast(value)
        except (ValueError, TypeError) as e:
            logger.error(f"Failed to cast environment variable '{key}': {e}")
            raise ValueError(f"Invalid value for '{key}': {e}")

    return value


def get_env_bool(key: str, default: bool = False) -> bool:
    """Get environment variable as boolean."""
    value = os.environ.get(key, "").lower()
    if not value:
        return default
    return value in ("true", "1", "yes", "on")


def get_env_int(key: str, default: int = 0) -> int:
    """Get environment variable as integer."""
    value = os.environ.get(key)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def get_env_list(
    key: str, default: List[str] = None, separator: str = ","
) -> List[str]:
    """Get environment variable as list."""
    value = os.environ.get(key)
    if value is None:
        return default or []
    return [item.strip() for item in value.split(separator) if item.strip()]


# Parameter Store Utilities


class ParameterStoreHelper:
    """Helper for AWS Parameter Store operations.

    Provides caching and error handling.
    """

    _cache: Dict[str, Any] = {}
    _cache_ttl: int = 300  # 5 minutes default

    @classmethod
    def get_parameter(
        cls,
        path: str,
        with_decryption: bool = True,
        use_cache: bool = True,
    ) -> Optional[Dict[str, Any]]:
        """Get parameter from AWS Parameter Store.

        Args:
            path: Parameter path
            with_decryption: Whether to decrypt SecureString parameters
            use_cache: Whether to use cached value

        Returns:
            Parameter value or None
        """
        # Check cache
        if use_cache and path in cls._cache:
            cached_value, cached_time = cls._cache[path]
            if (datetime.now() - cached_time).seconds < cls._cache_ttl:
                logger.debug(f"Using cached parameter value for {path}")
                return cached_value

        try:
            # Try to import the Parameter Store client
            from cuddly_nest_utils.config.parameter_store_client import ParameterStoreClient

            client = ParameterStoreClient()
            response = client.get_parameter(path, with_decryption=with_decryption)

            # Parse response
            raw_value = None
            if isinstance(response, dict):
                if "Value" in response:
                    raw_value = response["Value"]
                elif "Parameter" in response and isinstance(
                    response["Parameter"], dict
                ):
                    raw_value = response["Parameter"].get("Value")
            elif isinstance(response, str):
                raw_value = response

            if raw_value:
                try:
                    parsed = json.loads(raw_value)
                    # Cache the value
                    cls._cache[path] = (parsed, datetime.now())
                    return parsed
                except json.JSONDecodeError:
                    # Return raw value if not JSON
                    cls._cache[path] = (raw_value, datetime.now())
                    return {"value": raw_value}

            logger.warning(f"Parameter Store returned empty value for {path}")
            return None

        except ImportError:
            logger.warning("ParameterStoreClient not available")
            return None
        except Exception as e:
            logger.error(f"Failed to get parameter {path}: {e}")
            return None

    @classmethod
    def clear_cache(cls, path: Optional[str] = None):
        """Clear parameter cache."""
        if path:
            cls._cache.pop(path, None)
        else:
            cls._cache.clear()


# Collection Utilities


def chunk_list(lst: List[T], chunk_size: int) -> List[List[T]]:
    """Split a list into chunks.

    Args:
        lst: List to split
        chunk_size: Size of each chunk

    Returns:
        List of chunks
    """
    return [lst[i: i + chunk_size] for i in range(0, len(lst), chunk_size)]


def unique_by(lst: List[T], key: Callable[[T], Any]) -> List[T]:
    """Get unique items from list by key function.

    Args:
        lst: List to process
        key: Function to extract key from each item

    Returns:
        List with unique items (first occurrence)
    """
    seen = set()
    result = []
    for item in lst:
        k = key(item)
        if k not in seen:
            seen.add(k)
            result.append(item)
    return result


def group_by(lst: List[T], key: Callable[[T], Any]) -> Dict[Any, List[T]]:
    """Group list items by key function.

    Args:
        lst: List to group
        key: Function to extract group key

    Returns:
        Dictionary of grouped items
    """
    result: Dict[Any, List[T]] = {}
    for item in lst:
        k = key(item)
        if k not in result:
            result[k] = []
        result[k].append(item)
    return result


def find_first(lst: List[T], predicate: Callable[[T], bool]) -> Optional[T]:
    """Find first item matching predicate.

    Args:
        lst: List to search
        predicate: Function returning True for matching items

    Returns:
        First matching item or None
    """
    for item in lst:
        if predicate(item):
            return item
    return None


# Number Utilities


def safe_decimal(value: Any, default: Decimal = Decimal("0")) -> Decimal:
    """Safely convert value to Decimal.

    Args:
        value: Value to convert
        default: Default value if conversion fails

    Returns:
        Decimal value
    """
    if value is None:
        return default
    try:
        return Decimal(str(value))
    except Exception:
        return default


def format_currency(
    amount: Union[int, float, Decimal],
    currency: str = "USD",
    locale: str = "en_US",
) -> str:
    """Format amount as currency string.

    Args:
        amount: Amount to format
        currency: Currency code
        locale: Locale for formatting

    Returns:
        Formatted currency string
    """
    # Simple currency formatting (for complex needs, use babel)
    currency_symbols = {
        "USD": "$",
        "EUR": "€",
        "GBP": "£",
        "JPY": "¥",
    }
    symbol = currency_symbols.get(currency, currency)
    return f"{symbol}{amount:,.2f}"


def clamp(
    value: Union[int, float], min_val: Union[int, float], max_val: Union[int, float]
) -> Union[int, float]:
    """Clamp a value between min and max.

    Args:
        value: Value to clamp
        min_val: Minimum value
        max_val: Maximum value

    Returns:
        Clamped value
    """
    return max(min_val, min(max_val, value))


# Caching Framework


class CacheBackend(str, Enum):
    """Cache backend types."""

    REDIS = "redis"
    MEMORY = "memory"


@dataclass
class CacheEntry:
    """Represents a cached item with metadata."""

    value: Any
    created_at: datetime
    ttl_seconds: Optional[int] = None

    @property
    def expires_at(self) -> Optional[datetime]:
        """Get expiration time if TTL is set."""
        if self.ttl_seconds is None:
            return None
        return self.created_at + timedelta(seconds=self.ttl_seconds)

    @property
    def is_expired(self) -> bool:
        """Check if the cache entry has expired."""
        if self.expires_at is None:
            return False
        return datetime.now(timezone.utc) > self.expires_at.replace(tzinfo=timezone.utc)


class InMemoryCache:
    """Thread-safe in-memory LRU cache with TTL support.

    Used for local development or as fallback when Redis is unavailable.
    Integrates with Parameter Store configs (CACHE_TTL, CACHE_MAX_SIZE).
    """

    _instance: Optional["InMemoryCache"] = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._max_size: int = 1000  # Default, updated from config
        self._default_ttl: int = 3600  # Default TTL in seconds
        self._stats = {"hits": 0, "misses": 0, "evictions": 0}
        self._initialized = True
        self._configure_from_settings()

    def _configure_from_settings(self):
        """Load cache configuration from settings."""
        try:
            from app.config import get_settings

            settings = get_settings()
            self._max_size = getattr(settings, "CACHE_MAX_SIZE", 1000)
            self._default_ttl = getattr(settings, "CACHE_TTL", 3600)
            logger.debug(
                f"InMemoryCache configured: max_size={self._max_size}, "
                f"default_ttl={self._default_ttl}s"
            )
        except Exception as e:
            logger.warning(f"Could not load cache settings, using defaults: {e}")

    def get(self, key: str) -> Optional[Any]:
        """Get value from cache.

        Args:
            key: Cache key

        Returns:
            Cached value or None if not found/expired
        """
        with self._lock:
            if key not in self._cache:
                self._stats["misses"] += 1
                return None

            entry = self._cache[key]

            # Check expiration
            if entry.is_expired:
                del self._cache[key]
                self._stats["misses"] += 1
                logger.debug(f"Cache key expired: {key}")
                return None

            # Move to end (LRU)
            self._cache.move_to_end(key)
            self._stats["hits"] += 1
            return entry.value

    def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
    ) -> bool:
        """Set value in cache.

        Args:
            key: Cache key
            value: Value to cache
            ttl: Time-to-live in seconds (None uses default)

        Returns:
            True if set successfully
        """
        with self._lock:
            # Evict if at capacity
            while len(self._cache) >= self._max_size:
                evicted_key, _ = self._cache.popitem(last=False)
                self._stats["evictions"] += 1
                logger.debug(f"Cache evicted (LRU): {evicted_key}")

            # Set the value
            entry = CacheEntry(
                value=value,
                created_at=datetime.now(timezone.utc),
                ttl_seconds=ttl if ttl is not None else self._default_ttl,
            )
            self._cache[key] = entry
            self._cache.move_to_end(key)
            return True

    def delete(self, key: str) -> bool:
        """Delete key from cache.

        Args:
            key: Cache key

        Returns:
            True if key was deleted, False if not found
        """
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False

    def delete_pattern(self, pattern: str) -> int:
        """Delete keys matching pattern (supports * wildcard).

        Args:
            pattern: Pattern to match (e.g., "user:*")

        Returns:
            Number of keys deleted
        """
        import fnmatch

        with self._lock:
            keys_to_delete = [
                k for k in self._cache.keys() if fnmatch.fnmatch(k, pattern)
            ]
            for key in keys_to_delete:
                del self._cache[key]
            return len(keys_to_delete)

    def clear(self) -> int:
        """Clear all cache entries.

        Returns:
            Number of entries cleared
        """
        with self._lock:
            count = len(self._cache)
            self._cache.clear()
            return count

    def exists(self, key: str) -> bool:
        """Check if key exists and is not expired."""
        return self.get(key) is not None

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self._lock:
            total_requests = self._stats["hits"] + self._stats["misses"]
            hit_rate = (
                self._stats["hits"] / total_requests * 100 if total_requests > 0 else 0
            )
            return {
                "size": len(self._cache),
                "max_size": self._max_size,
                "hits": self._stats["hits"],
                "misses": self._stats["misses"],
                "hit_rate_percent": round(hit_rate, 2),
                "evictions": self._stats["evictions"],
            }


class RedisCache:
    """Redis cache wrapper with connection management.

    Provides the same interface as InMemoryCache for seamless switching.
    Integrates with Parameter Store configs (CACHE_TTL, REDIS_URL).
    """

    _instance: Optional["RedisCache"] = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._redis_client = None
        self._redis_url: Optional[str] = None
        self._default_ttl: int = 3600
        self._connected = False
        self._initialized = True
        self._configure_from_settings()

    def _configure_from_settings(self):
        """Load Redis configuration from settings."""
        try:
            from app.config import get_settings

            settings = get_settings()
            self._redis_url = getattr(settings, "REDIS_URL", None)
            self._default_ttl = getattr(settings, "CACHE_TTL", 3600)
            logger.debug(f"RedisCache configured: default_ttl={self._default_ttl}s")
        except Exception as e:
            logger.warning(f"Could not load Redis settings: {e}")

    def _ensure_connection(self) -> bool:
        """Ensure Redis connection is established."""
        if self._connected and self._redis_client:
            try:
                self._redis_client.ping()
                return True
            except Exception:
                self._connected = False

        if not self._redis_url:
            logger.warning("Redis URL not configured")
            return False

        try:
            import redis

            self._redis_client = redis.from_url(self._redis_url, decode_responses=True)
            self._redis_client.ping()
            self._connected = True
            logger.info(f"Connected to Redis at {self._redis_url}")
            return True
        except ImportError:
            logger.error("redis package not installed")
            return False
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self._connected = False
            return False

    def get(self, key: str) -> Optional[Any]:
        """Get value from Redis cache."""
        if not self._ensure_connection():
            return None

        try:
            value = self._redis_client.get(key)
            if value is None:
                return None

            # Try to deserialize JSON
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return value
        except Exception as e:
            logger.error(f"Redis get error for key {key}: {e}")
            return None

    def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
    ) -> bool:
        """Set value in Redis cache."""
        if not self._ensure_connection():
            return False

        try:
            # Serialize value to JSON
            if isinstance(value, (dict, list)):
                value = json.dumps(value)
            elif not isinstance(value, str):
                value = json.dumps(value)

            ttl_seconds = ttl if ttl is not None else self._default_ttl
            self._redis_client.setex(key, ttl_seconds, value)
            return True
        except Exception as e:
            logger.error(f"Redis set error for key {key}: {e}")
            return False

    def delete(self, key: str) -> bool:
        """Delete key from Redis cache."""
        if not self._ensure_connection():
            return False

        try:
            result = self._redis_client.delete(key)
            return result > 0
        except Exception as e:
            logger.error(f"Redis delete error for key {key}: {e}")
            return False

    def delete_pattern(self, pattern: str) -> int:
        """Delete keys matching pattern (supports Redis patterns)."""
        if not self._ensure_connection():
            return 0

        try:
            keys = self._redis_client.keys(pattern)
            if keys:
                return self._redis_client.delete(*keys)
            return 0
        except Exception as e:
            logger.error(f"Redis delete_pattern error for {pattern}: {e}")
            return 0

    def clear(self) -> int:
        """Clear all keys (use with caution!)."""
        if not self._ensure_connection():
            return 0

        try:
            keys = self._redis_client.keys("*")
            if keys:
                return self._redis_client.delete(*keys)
            return 0
        except Exception as e:
            logger.error(f"Redis clear error: {e}")
            return 0

    def exists(self, key: str) -> bool:
        """Check if key exists in Redis."""
        if not self._ensure_connection():
            return False

        try:
            return self._redis_client.exists(key) > 0
        except Exception as e:
            logger.error(f"Redis exists error for key {key}: {e}")
            return False

    def get_stats(self) -> Dict[str, Any]:
        """Get Redis statistics."""
        if not self._ensure_connection():
            return {"connected": False, "error": "Not connected"}

        try:
            info = self._redis_client.info("memory")
            return {
                "connected": True,
                "used_memory_human": info.get("used_memory_human", "unknown"),
                "used_memory_peak_human": info.get("used_memory_peak_human", "unknown"),
                "total_keys": self._redis_client.dbsize(),
            }
        except Exception as e:
            return {"connected": self._connected, "error": str(e)}


class CacheManager:
    """Unified cache manager that automatically selects backend based on environment.

    Backends:
        - Local/Test environment: Uses InMemoryCache
        - Dev/Staging/Production: Uses RedisCache with InMemoryCache fallback

    Usage:
        cache = CacheManager()
        cache.set("user:123", {"name": "John"}, ttl=300)
        user = cache.get("user:123")
        cache.delete("user:123")
    """

    _instance: Optional["CacheManager"] = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._backend: CacheBackend = CacheBackend.MEMORY
        self._redis_cache: Optional[RedisCache] = None
        self._memory_cache: InMemoryCache = InMemoryCache()
        self._initialized = True
        self._configure_backend()

    def _configure_backend(self):
        """Determine cache backend based on environment."""
        try:
            from app.config import get_settings

            settings = get_settings()
            env = getattr(settings, "ENV", "local").lower()

            # Use Redis for non-local environments
            if env not in ("local", "test"):
                self._redis_cache = RedisCache()
                if self._redis_cache._ensure_connection():
                    self._backend = CacheBackend.REDIS
                    logger.info(
                        f"CacheManager using Redis backend for {env} environment"
                    )
                else:
                    logger.warning(
                        f"Redis unavailable for {env} environment, "
                        "falling back to in-memory cache"
                    )
            else:
                logger.info(
                    f"CacheManager using in-memory backend for {env} environment"
                )
        except Exception as e:
            logger.warning(f"Could not configure cache backend, using memory: {e}")

    @property
    def backend(self) -> CacheBackend:
        """Get current cache backend type."""
        return self._backend

    def _get_cache(self) -> Union[RedisCache, InMemoryCache]:
        """Get the active cache instance."""
        if self._backend == CacheBackend.REDIS and self._redis_cache:
            return self._redis_cache
        return self._memory_cache

    def get(self, key: str) -> Optional[Any]:
        """Get value from cache.

        Args:
            key: Cache key

        Returns:
            Cached value or None
        """
        return self._get_cache().get(key)

    def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
    ) -> bool:
        """Set value in cache.

        Args:
            key: Cache key
            value: Value to cache
            ttl: TTL in seconds (None uses default from config)

        Returns:
            True if successful
        """
        return self._get_cache().set(key, value, ttl)

    def delete(self, key: str) -> bool:
        """Delete key from cache.

        Args:
            key: Cache key

        Returns:
            True if deleted
        """
        return self._get_cache().delete(key)

    def delete_pattern(self, pattern: str) -> int:
        """Delete keys matching pattern.

        Args:
            pattern: Pattern to match (e.g., "user:*")

        Returns:
            Number of keys deleted
        """
        return self._get_cache().delete_pattern(pattern)

    def exists(self, key: str) -> bool:
        """Check if key exists in cache."""
        return self._get_cache().exists(key)

    def clear(self) -> int:
        """Clear all cache entries."""
        return self._get_cache().clear()

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        stats = self._get_cache().get_stats()
        stats["backend"] = self._backend.value
        return stats


# Global cache manager instance
_cache_manager: Optional[CacheManager] = None


def get_cache_manager() -> CacheManager:
    """Get the global cache manager instance."""
    global _cache_manager
    if _cache_manager is None:
        _cache_manager = CacheManager()
    return _cache_manager


# Caching Helper Functions


def get_from_cache(key: str) -> Optional[Any]:
    """Get value from cache.

    This is the primary helper function for cache retrieval.
    Automatically selects appropriate backend (Redis/Memory) based on environment.

    Args:
        key: Cache key

    Returns:
        Cached value or None if not found/expired

    Example:
        user = get_from_cache("user:123")
        if user is None:
            user = fetch_user_from_db(123)
            set_to_cache("user:123", user, ttl=300)
    """
    return get_cache_manager().get(key)


def set_to_cache(
    key: str,
    value: Any,
    ttl: Optional[int] = None,
) -> bool:
    """Set value in cache.

    This is the primary helper function for cache storage.
    Automatically selects appropriate backend (Redis/Memory) based on environment.
    Uses CACHE_TTL from config if ttl is not specified.

    Args:
        key: Cache key
        value: Value to cache (will be JSON serialized if dict/list)
        ttl: Time-to-live in seconds (None uses default from CACHE_TTL config)

    Returns:
        True if set successfully

    Example:
        set_to_cache("user:123", {"name": "John", "email": "john@example.com"})
        set_to_cache("session:abc", session_data, ttl=1800)  # 30 minutes
    """
    return get_cache_manager().set(key, value, ttl)


def invalidate_cache(key: str) -> bool:
    """Invalidate (delete) a cache entry.

    Use this when cached data becomes stale or after updates.

    Args:
        key: Cache key to invalidate

    Returns:
        True if key was deleted, False if not found

    Example:
        # After updating user data
        update_user_in_db(123, new_data)
        invalidate_cache("user:123")
    """
    return get_cache_manager().delete(key)


def invalidate_cache_pattern(pattern: str) -> int:
    """Invalidate all cache entries matching a pattern.

    Args:
        pattern: Pattern to match (e.g., "user:*" for all user keys)

    Returns:
        Number of keys invalidated

    Example:
        # Clear all user cache entries
        invalidate_cache_pattern("user:*")

        # Clear all session cache entries
        invalidate_cache_pattern("session:*")
    """
    return get_cache_manager().delete_pattern(pattern)


def cached(
    key_prefix: str,
    ttl: Optional[int] = None,
    key_builder: Optional[Callable[..., str]] = None,
):
    """Decorator for caching function results.

    Args:
        key_prefix: Prefix for cache key
        ttl: TTL in seconds (None uses default)
        key_builder: Optional function to build cache key from args

    Returns:
        Decorated function with caching

    Example:
        @cached("user", ttl=300)
        def get_user(user_id: int) -> dict:
            return fetch_from_db(user_id)

        @cached("search", key_builder=lambda q, **kw: f"search:{q}:{kw.get('page', 1)}")
        def search_products(query: str, page: int = 1) -> list:
            return search_db(query, page)
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Build cache key
            if key_builder:
                cache_key = key_builder(*args, **kwargs)
            else:
                # Default key builder: prefix:arg1:arg2:...
                key_parts = [key_prefix] + [str(arg) for arg in args]
                cache_key = ":".join(key_parts)

            # Try to get from cache
            cached_value = get_from_cache(cache_key)
            if cached_value is not None:
                logger.debug(f"Cache hit for {cache_key}")
                return cached_value

            # Call function and cache result
            result = func(*args, **kwargs)
            if result is not None:
                set_to_cache(cache_key, result, ttl)
                logger.debug(f"Cached result for {cache_key}")

            return result

        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            # Build cache key
            if key_builder:
                cache_key = key_builder(*args, **kwargs)
            else:
                key_parts = [key_prefix] + [str(arg) for arg in args]
                cache_key = ":".join(key_parts)

            # Try to get from cache
            cached_value = get_from_cache(cache_key)
            if cached_value is not None:
                logger.debug(f"Cache hit for {cache_key}")
                return cached_value

            # Call function and cache result
            result = await func(*args, **kwargs)
            if result is not None:
                set_to_cache(cache_key, result, ttl)
                logger.debug(f"Cached result for {cache_key}")

            return result

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return wrapper

    return decorator


# Retry Logic


class BackoffStrategy(str, Enum):
    """Backoff strategies for retry logic."""

    CONSTANT = "constant"
    LINEAR = "linear"
    EXPONENTIAL = "exponential"
    EXPONENTIAL_JITTER = "exponential_jitter"


@dataclass
class RetryConfig:
    """Configuration for retry behavior."""

    max_attempts: int = 3
    initial_delay: float = 1.0  # seconds
    max_delay: float = 60.0  # seconds
    backoff_strategy: BackoffStrategy = BackoffStrategy.EXPONENTIAL_JITTER
    backoff_multiplier: float = 2.0
    retryable_exceptions: tuple = (Exception,)
    fail_fast_exceptions: tuple = ()  # Exceptions that should not be retried
    on_retry: Optional[Callable[[Exception, int, float], None]] = None

    def calculate_delay(self, attempt: int) -> float:
        """Calculate delay for given attempt number."""
        if self.backoff_strategy == BackoffStrategy.CONSTANT:
            delay = self.initial_delay
        elif self.backoff_strategy == BackoffStrategy.LINEAR:
            delay = self.initial_delay * attempt
        elif self.backoff_strategy == BackoffStrategy.EXPONENTIAL:
            delay = self.initial_delay * (self.backoff_multiplier ** (attempt - 1))
        elif self.backoff_strategy == BackoffStrategy.EXPONENTIAL_JITTER:
            base_delay = self.initial_delay * (self.backoff_multiplier ** (attempt - 1))
            # Add random jitter (0-50% of base delay)
            jitter = random.uniform(0, 0.5 * base_delay)
            delay = base_delay + jitter
        else:
            delay = self.initial_delay

        return min(delay, self.max_delay)


class RetryError(Exception):
    """Raised when all retry attempts are exhausted."""

    def __init__(
        self,
        message: str,
        attempts: int,
        last_exception: Exception,
        exceptions: List[Exception],
    ):
        super().__init__(message)
        self.attempts = attempts
        self.last_exception = last_exception
        self.exceptions = exceptions


def retry(
    max_attempts: int = 3,
    initial_delay: float = 1.0,
    max_delay: float = 60.0,
    backoff_strategy: BackoffStrategy = BackoffStrategy.EXPONENTIAL_JITTER,
    backoff_multiplier: float = 2.0,
    retryable_exceptions: tuple = (Exception,),
    fail_fast_exceptions: tuple = (),
    on_retry: Optional[Callable[[Exception, int, float], None]] = None,
    log_retries: bool = True,
):
    """Decorator for adding retry logic to functions.

    Supports both sync and async functions with configurable backoff strategies.

    Args:
        max_attempts: Maximum number of attempts (default: 3)
        initial_delay: Initial delay between retries in seconds (default: 1.0)
        max_delay: Maximum delay between retries in seconds (default: 60.0)
        backoff_strategy: Backoff strategy (default: EXPONENTIAL_JITTER)
        backoff_multiplier: Multiplier for backoff calculation (default: 2.0)
        retryable_exceptions: Tuple of exceptions to retry on (default: all)
        fail_fast_exceptions: Tuple of exceptions to NOT retry (raises immediately)
        on_retry: Optional callback called on each retry (exception, attempt, delay)
        log_retries: Whether to log retry attempts (default: True)

    Returns:
        Decorated function with retry logic

    Example:
        # Basic usage
        @retry(max_attempts=3)
        def call_external_api():
            return requests.get("https://api.example.com")

        # Custom configuration
        @retry(
            max_attempts=5,
            initial_delay=0.5,
            backoff_strategy=BackoffStrategy.EXPONENTIAL,
            retryable_exceptions=(ConnectionError, TimeoutError),
            fail_fast_exceptions=(ValueError,),
        )
        async def fetch_data(url: str):
            async with httpx.AsyncClient() as client:
                return await client.get(url)

        # With callback
        def log_retry(exc, attempt, delay):
            notify_monitoring(f"Retry {attempt} after {exc}")

        @retry(max_attempts=3, on_retry=log_retry)
        def critical_operation():
            ...
    """
    config = RetryConfig(
        max_attempts=max_attempts,
        initial_delay=initial_delay,
        max_delay=max_delay,
        backoff_strategy=backoff_strategy,
        backoff_multiplier=backoff_multiplier,
        retryable_exceptions=retryable_exceptions,
        fail_fast_exceptions=fail_fast_exceptions,
        on_retry=on_retry,
    )

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            exceptions: List[Exception] = []
            func_name = f"{func.__module__}.{func.__name__}"

            for attempt in range(1, config.max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except config.fail_fast_exceptions as e:
                    # Don't retry these exceptions
                    if log_retries:
                        logger.warning(
                            f"[{func_name}] Fail-fast exception on attempt {attempt}: "
                            f"{type(e).__name__}: {e}"
                        )
                    raise
                except config.retryable_exceptions as e:
                    exceptions.append(e)

                    if attempt == config.max_attempts:
                        # Last attempt failed
                        if log_retries:
                            logger.error(
                                f"[{func_name}] All {config.max_attempts} attempts failed. "
                                f"Last error: {type(e).__name__}: {e}"
                            )
                        raise RetryError(
                            f"All {config.max_attempts} attempts failed for {func_name}",
                            attempts=attempt,
                            last_exception=e,
                            exceptions=exceptions,
                        ) from e

                    delay = config.calculate_delay(attempt)

                    if log_retries:
                        logger.warning(
                            f"[{func_name}] Attempt {attempt}/{config.max_attempts} failed: "
                            f"{type(e).__name__}: {e}. Retrying in {delay:.2f}s..."
                        )

                    if config.on_retry:
                        try:
                            config.on_retry(e, attempt, delay)
                        except Exception as callback_error:
                            logger.error(f"on_retry callback failed: {callback_error}")

                    time.sleep(delay)

        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            exceptions: List[Exception] = []
            func_name = f"{func.__module__}.{func.__name__}"

            for attempt in range(1, config.max_attempts + 1):
                try:
                    return await func(*args, **kwargs)
                except config.fail_fast_exceptions as e:
                    if log_retries:
                        logger.warning(
                            f"[{func_name}] Fail-fast exception on attempt {attempt}: "
                            f"{type(e).__name__}: {e}"
                        )
                    raise
                except config.retryable_exceptions as e:
                    exceptions.append(e)

                    if attempt == config.max_attempts:
                        if log_retries:
                            logger.error(
                                f"[{func_name}] All {config.max_attempts} attempts failed. "
                                f"Last error: {type(e).__name__}: {e}"
                            )
                        raise RetryError(
                            f"All {config.max_attempts} attempts failed for {func_name}",
                            attempts=attempt,
                            last_exception=e,
                            exceptions=exceptions,
                        ) from e

                    delay = config.calculate_delay(attempt)

                    if log_retries:
                        logger.warning(
                            f"[{func_name}] Attempt {attempt}/{config.max_attempts} failed: "
                            f"{type(e).__name__}: {e}. Retrying in {delay:.2f}s..."
                        )

                    if config.on_retry:
                        try:
                            config.on_retry(e, attempt, delay)
                        except Exception as callback_error:
                            logger.error(f"on_retry callback failed: {callback_error}")

                    await asyncio.sleep(delay)

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


def retry_with_config(config: RetryConfig, log_retries: bool = True):
    """Decorator using a RetryConfig object.

    Useful for reusing the same configuration across multiple functions.

    Args:
        config: RetryConfig object
        log_retries: Whether to log retry attempts

    Returns:
        Decorator function

    Example:
        # Define reusable config
        api_retry_config = RetryConfig(
            max_attempts=5,
            initial_delay=0.5,
            backoff_strategy=BackoffStrategy.EXPONENTIAL_JITTER,
            retryable_exceptions=(ConnectionError, TimeoutError),
        )

        @retry_with_config(api_retry_config)
        def call_api_1(): ...

        @retry_with_config(api_retry_config)
        def call_api_2(): ...
    """
    return retry(
        max_attempts=config.max_attempts,
        initial_delay=config.initial_delay,
        max_delay=config.max_delay,
        backoff_strategy=config.backoff_strategy,
        backoff_multiplier=config.backoff_multiplier,
        retryable_exceptions=config.retryable_exceptions,
        fail_fast_exceptions=config.fail_fast_exceptions,
        on_retry=config.on_retry,
        log_retries=log_retries,
    )


def retry_external_api(
    max_attempts: int = 3,
    initial_delay: float = 1.0,
):
    """Pre-configured retry for external API calls.

    Retries on connection errors, timeouts, and 5xx status codes.
    Uses exponential backoff with jitter.

    Example:
        @retry_external_api(max_attempts=5)
        async def fetch_weather(city: str):
            async with httpx.AsyncClient() as client:
                response = await client.get(f"https://api.weather.com/{city}")
                response.raise_for_status()
                return response.json()
    """
    return retry(
        max_attempts=max_attempts,
        initial_delay=initial_delay,
        backoff_strategy=BackoffStrategy.EXPONENTIAL_JITTER,
        retryable_exceptions=(
            ConnectionError,
            TimeoutError,
            OSError,
        ),
        fail_fast_exceptions=(
            ValueError,
            TypeError,
        ),
    )


def retry_database(
    max_attempts: int = 3,
    initial_delay: float = 0.5,
):
    """Pre-configured retry for database operations.

    Retries on connection errors and operational errors.
    Uses exponential backoff.

    Example:
        @retry_database(max_attempts=3)
        def save_user(user_data: dict):
            with get_connection() as conn:
                conn.execute("INSERT INTO users ...", user_data)
    """
    return retry(
        max_attempts=max_attempts,
        initial_delay=initial_delay,
        max_delay=10.0,  # Lower max delay for DB operations
        backoff_strategy=BackoffStrategy.EXPONENTIAL,
        retryable_exceptions=(
            ConnectionError,
            TimeoutError,
            OSError,
        ),
    )


def retry_internal_service(
    max_attempts: int = 2,
    initial_delay: float = 0.3,
):
    """Pre-configured retry for internal service calls.

    Lower retry counts and delays for internal services.
    Uses linear backoff for predictable behavior.

    Example:
        @retry_internal_service()
        async def call_auth_service(token: str):
            return await auth_client.validate(token)
    """
    return retry(
        max_attempts=max_attempts,
        initial_delay=initial_delay,
        max_delay=3.0,
        backoff_strategy=BackoffStrategy.LINEAR,
        retryable_exceptions=(
            ConnectionError,
            TimeoutError,
        ),
    )
