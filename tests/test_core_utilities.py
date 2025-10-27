"""
Unit Tests for Core Utilities Module

Tests for:
- Caching Framework (InMemoryCache, get_from_cache, set_to_cache, invalidate_cache)
- Retry Logic (@retry decorator, BackoffStrategy, RetryConfig)
- Utility Functions (generate_uuid, safe_get, deep_merge, etc.)
"""

import asyncio
import time
from unittest.mock import MagicMock, patch

import pytest


class TestCachingFramework:
    """Tests for the caching framework."""

    def test_in_memory_cache_set_and_get(self):
        """Test basic set and get operations."""
        from app.core.utilities import InMemoryCache

        cache = InMemoryCache()
        cache.clear()  # Clear any existing data

        # Set a value
        result = cache.set("test_key", {"name": "John"}, ttl=60)
        assert result is True

        # Get the value
        value = cache.get("test_key")
        assert value == {"name": "John"}

    def test_in_memory_cache_delete(self):
        """Test delete operation."""
        from app.core.utilities import InMemoryCache

        cache = InMemoryCache()
        cache.set("delete_key", "value", ttl=60)

        # Delete the key
        result = cache.delete("delete_key")
        assert result is True

        # Verify it's gone
        assert cache.get("delete_key") is None

    def test_in_memory_cache_delete_nonexistent(self):
        """Test deleting a non-existent key."""
        from app.core.utilities import InMemoryCache

        cache = InMemoryCache()
        result = cache.delete("nonexistent_key")
        assert result is False

    def test_in_memory_cache_exists(self):
        """Test exists operation."""
        from app.core.utilities import InMemoryCache

        cache = InMemoryCache()
        cache.set("exists_key", "value", ttl=60)

        assert cache.exists("exists_key") is True
        assert cache.exists("nonexistent") is False

    def test_in_memory_cache_pattern_delete(self):
        """Test pattern-based deletion."""
        from app.core.utilities import InMemoryCache

        cache = InMemoryCache()
        cache.clear()

        # Set multiple keys
        cache.set("user:1", {"id": 1}, ttl=60)
        cache.set("user:2", {"id": 2}, ttl=60)
        cache.set("user:3", {"id": 3}, ttl=60)
        cache.set("product:1", {"id": 1}, ttl=60)

        # Delete all user:* keys
        count = cache.delete_pattern("user:*")
        assert count == 3

        # Verify user keys are gone
        assert cache.get("user:1") is None
        assert cache.get("user:2") is None
        assert cache.get("user:3") is None

        # Verify product key still exists
        assert cache.get("product:1") == {"id": 1}

    def test_in_memory_cache_stats(self):
        """Test cache statistics."""
        from app.core.utilities import InMemoryCache

        cache = InMemoryCache()
        cache.clear()

        # Generate some hits and misses
        cache.set("stats_key", "value", ttl=60)
        cache.get("stats_key")  # Hit
        cache.get("nonexistent")  # Miss

        stats = cache.get_stats()
        assert "hits" in stats
        assert "misses" in stats
        assert "size" in stats
        assert "max_size" in stats

    def test_helper_get_from_cache(self):
        """Test get_from_cache helper function."""
        from app.core.utilities import get_from_cache, set_to_cache

        set_to_cache("helper_test", {"data": "value"}, ttl=60)
        result = get_from_cache("helper_test")
        assert result == {"data": "value"}

    def test_helper_set_to_cache(self):
        """Test set_to_cache helper function."""
        from app.core.utilities import get_from_cache, set_to_cache

        result = set_to_cache("set_test", {"key": "value"}, ttl=60)
        assert result is True

        cached = get_from_cache("set_test")
        assert cached == {"key": "value"}

    def test_helper_invalidate_cache(self):
        """Test invalidate_cache helper function."""
        from app.core.utilities import get_from_cache, invalidate_cache, set_to_cache

        set_to_cache("invalidate_test", "value", ttl=60)
        result = invalidate_cache("invalidate_test")
        assert result is True

        assert get_from_cache("invalidate_test") is None

    def test_helper_invalidate_cache_pattern(self):
        """Test invalidate_cache_pattern helper function."""
        from app.core.utilities import get_from_cache, invalidate_cache_pattern, set_to_cache

        set_to_cache("pattern:1", "a", ttl=60)
        set_to_cache("pattern:2", "b", ttl=60)

        count = invalidate_cache_pattern("pattern:*")
        assert count == 2

        assert get_from_cache("pattern:1") is None
        assert get_from_cache("pattern:2") is None


class TestCachedDecorator:
    """Tests for the @cached decorator."""

    def test_cached_decorator_caches_result(self):
        """Test that @cached decorator caches function results."""
        from app.core.utilities import cached, invalidate_cache

        call_count = 0

        @cached("test_func", ttl=60)
        def expensive_function(x: int) -> int:
            nonlocal call_count
            call_count += 1
            return x * 2

        # Clear any cached value
        invalidate_cache("test_func:5")

        # First call - should execute function
        result1 = expensive_function(5)
        assert result1 == 10
        assert call_count == 1

        # Second call - should use cache
        result2 = expensive_function(5)
        assert result2 == 10
        assert call_count == 1  # Should NOT increment

    def test_cached_decorator_different_args(self):
        """Test that different arguments create different cache keys."""
        from app.core.utilities import cached, invalidate_cache_pattern

        call_count = 0

        @cached("diff_args", ttl=60)
        def compute(x: int) -> int:
            nonlocal call_count
            call_count += 1
            return x * 3

        # Clear cache
        invalidate_cache_pattern("diff_args:*")
        call_count = 0

        compute(1)
        compute(2)
        compute(1)

        assert call_count == 2


class TestRetryLogic:
    """Tests for the retry logic."""

    def test_retry_config_exponential_delay(self):
        """Test exponential backoff delay calculation."""
        from app.core.utilities import BackoffStrategy, RetryConfig

        config = RetryConfig(
            max_attempts=5,
            initial_delay=1.0,
            backoff_strategy=BackoffStrategy.EXPONENTIAL,
            backoff_multiplier=2.0,
        )

        delay1 = config.calculate_delay(1)
        delay2 = config.calculate_delay(2)
        delay3 = config.calculate_delay(3)

        assert delay1 == 1.0
        assert delay2 == 2.0
        assert delay3 == 4.0

    def test_retry_config_linear_delay(self):
        """Test linear backoff delay calculation."""
        from app.core.utilities import BackoffStrategy, RetryConfig

        config = RetryConfig(
            max_attempts=5,
            initial_delay=1.0,
            backoff_strategy=BackoffStrategy.LINEAR,
        )

        delay1 = config.calculate_delay(1)
        delay2 = config.calculate_delay(2)
        delay3 = config.calculate_delay(3)

        assert delay1 == 1.0
        assert delay2 == 2.0
        assert delay3 == 3.0

    def test_retry_config_constant_delay(self):
        """Test constant backoff delay calculation."""
        from app.core.utilities import BackoffStrategy, RetryConfig

        config = RetryConfig(
            max_attempts=5,
            initial_delay=2.0,
            backoff_strategy=BackoffStrategy.CONSTANT,
        )

        delay1 = config.calculate_delay(1)
        delay2 = config.calculate_delay(2)
        delay3 = config.calculate_delay(3)

        assert delay1 == 2.0
        assert delay2 == 2.0
        assert delay3 == 2.0

    def test_retry_config_max_delay(self):
        """Test that delay doesn't exceed max_delay."""
        from app.core.utilities import BackoffStrategy, RetryConfig

        config = RetryConfig(
            max_attempts=10,
            initial_delay=10.0,
            max_delay=30.0,
            backoff_strategy=BackoffStrategy.EXPONENTIAL,
            backoff_multiplier=2.0,
        )

        # 10 * 2^4 = 160, but should be capped at 30
        delay5 = config.calculate_delay(5)
        assert delay5 == 30.0

    def test_retry_decorator_succeeds_first_try(self):
        """Test retry decorator with immediate success."""
        from app.core.utilities import retry

        call_count = 0

        @retry(max_attempts=3, initial_delay=0.01, log_retries=False)
        def always_succeeds():
            nonlocal call_count
            call_count += 1
            return "success"

        result = always_succeeds()
        assert result == "success"
        assert call_count == 1

    def test_retry_decorator_retries_on_failure(self):
        """Test retry decorator retries on failure."""
        from app.core.utilities import retry

        call_count = 0

        @retry(max_attempts=3, initial_delay=0.01, log_retries=False)
        def fails_then_succeeds():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ConnectionError("Simulated failure")
            return "success"

        result = fails_then_succeeds()
        assert result == "success"
        assert call_count == 3

    def test_retry_decorator_raises_after_max_attempts(self):
        """Test retry decorator raises RetryError after max attempts."""
        from app.core.utilities import RetryError, retry

        call_count = 0

        @retry(max_attempts=3, initial_delay=0.01, log_retries=False)
        def always_fails():
            nonlocal call_count
            call_count += 1
            raise ConnectionError("Always fails")

        with pytest.raises(RetryError) as exc_info:
            always_fails()

        assert call_count == 3
        assert exc_info.value.attempts == 3
        assert isinstance(exc_info.value.last_exception, ConnectionError)

    def test_retry_decorator_fail_fast_exceptions(self):
        """Test retry decorator doesn't retry fail-fast exceptions."""
        from app.core.utilities import retry

        call_count = 0

        @retry(
            max_attempts=3,
            initial_delay=0.01,
            fail_fast_exceptions=(ValueError,),
            log_retries=False,
        )
        def raises_value_error():
            nonlocal call_count
            call_count += 1
            raise ValueError("Don't retry this")

        with pytest.raises(ValueError):
            raises_value_error()

        # Should only be called once (no retries)
        assert call_count == 1

    def test_retry_decorator_on_retry_callback(self):
        """Test retry decorator calls on_retry callback."""
        from app.core.utilities import retry

        callback_calls = []

        def on_retry_callback(exc, attempt, delay):
            callback_calls.append((type(exc).__name__, attempt, delay))

        @retry(
            max_attempts=3,
            initial_delay=0.01,
            on_retry=on_retry_callback,
            log_retries=False,
        )
        def fails_twice():
            if len(callback_calls) < 2:
                raise ConnectionError("Fail")
            return "success"

        result = fails_twice()
        assert result == "success"
        assert len(callback_calls) == 2
        assert callback_calls[0][0] == "ConnectionError"
        assert callback_calls[1][0] == "ConnectionError"


class TestRetryDecoratorAsync:
    """Tests for async retry decorator."""

    @pytest.mark.asyncio
    async def test_async_retry_succeeds(self):
        """Test async retry decorator succeeds."""
        from app.core.utilities import retry

        call_count = 0

        @retry(max_attempts=3, initial_delay=0.01, log_retries=False)
        async def async_success():
            nonlocal call_count
            call_count += 1
            await asyncio.sleep(0.001)
            return "async_success"

        result = await async_success()
        assert result == "async_success"
        assert call_count == 1

    @pytest.mark.asyncio
    async def test_async_retry_retries(self):
        """Test async retry decorator retries on failure."""
        from app.core.utilities import retry

        call_count = 0

        @retry(max_attempts=3, initial_delay=0.01, log_retries=False)
        async def async_fails_then_succeeds():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise TimeoutError("Simulated timeout")
            return "success"

        result = await async_fails_then_succeeds()
        assert result == "success"
        assert call_count == 2


class TestPreConfiguredRetryDecorators:
    """Tests for pre-configured retry decorators."""

    def test_retry_external_api(self):
        """Test retry_external_api decorator."""
        from app.core.utilities import retry_external_api

        call_count = 0

        @retry_external_api(max_attempts=2)
        def external_api_call():
            nonlocal call_count
            call_count += 1
            return "api_response"

        result = external_api_call()
        assert result == "api_response"
        assert call_count == 1

    def test_retry_database(self):
        """Test retry_database decorator."""
        from app.core.utilities import retry_database

        call_count = 0

        @retry_database(max_attempts=2)
        def db_operation():
            nonlocal call_count
            call_count += 1
            return "db_result"

        result = db_operation()
        assert result == "db_result"
        assert call_count == 1

    def test_retry_internal_service(self):
        """Test retry_internal_service decorator."""
        from app.core.utilities import retry_internal_service

        call_count = 0

        @retry_internal_service()
        def internal_call():
            nonlocal call_count
            call_count += 1
            return "internal_result"

        result = internal_call()
        assert result == "internal_result"
        assert call_count == 1


class TestUtilityFunctions:
    """Tests for utility functions."""

    def test_generate_uuid(self):
        """Test UUID generation."""
        from app.core.utilities import generate_uuid

        uuid1 = generate_uuid()
        uuid2 = generate_uuid()

        assert uuid1 != uuid2
        assert len(uuid1) == 36
        assert "-" in uuid1

    def test_generate_short_id(self):
        """Test short ID generation."""
        from app.core.utilities import generate_short_id

        short_id = generate_short_id(8)
        assert len(short_id) == 8

        short_id_16 = generate_short_id(16)
        assert len(short_id_16) == 16

    def test_generate_hash(self):
        """Test hash generation."""
        from app.core.utilities import generate_hash

        hash1 = generate_hash("test_data")
        hash2 = generate_hash("test_data")
        hash3 = generate_hash("different_data")

        assert hash1 == hash2  # Same input, same output
        assert hash1 != hash3  # Different input, different output

    def test_safe_get(self):
        """Test safe nested dict access."""
        from app.core.utilities import safe_get

        data = {"user": {"address": {"city": "NYC"}}}

        assert safe_get(data, "user.address.city") == "NYC"
        assert safe_get(data, "user.phone", "N/A") == "N/A"
        assert safe_get(data, "nonexistent.path") is None

    def test_deep_merge(self):
        """Test deep dictionary merge."""
        from app.core.utilities import deep_merge

        base = {"a": 1, "nested": {"x": 1, "y": 2}}
        override = {"b": 2, "nested": {"y": 3, "z": 4}}

        result = deep_merge(base, override)

        assert result["a"] == 1
        assert result["b"] == 2
        assert result["nested"]["x"] == 1
        assert result["nested"]["y"] == 3
        assert result["nested"]["z"] == 4

    def test_flatten_dict(self):
        """Test dictionary flattening."""
        from app.core.utilities import flatten_dict

        nested = {"a": {"b": {"c": 1}}}
        flattened = flatten_dict(nested)

        assert flattened == {"a.b.c": 1}

    def test_pick(self):
        """Test picking specific keys from dict."""
        from app.core.utilities import pick

        data = {"a": 1, "b": 2, "c": 3}
        result = pick(data, ["a", "c"])

        assert result == {"a": 1, "c": 3}

    def test_omit(self):
        """Test omitting specific keys from dict."""
        from app.core.utilities import omit

        data = {"a": 1, "b": 2, "c": 3}
        result = omit(data, ["b"])

        assert result == {"a": 1, "c": 3}

    def test_remove_none_values(self):
        """Test removing None values from dict."""
        from app.core.utilities import remove_none_values

        data = {"a": 1, "b": None, "c": 3}
        result = remove_none_values(data)

        assert result == {"a": 1, "c": 3}


class TestDateTimeUtils:
    """Tests for DateTimeUtils class."""

    def test_utc_now(self):
        """Test getting current UTC time."""
        from app.core.utilities import DateTimeUtils

        now = DateTimeUtils.utc_now()
        assert now is not None
        assert now.tzinfo is not None

    def test_to_iso_from_iso(self):
        """Test ISO string conversion."""
        from datetime import datetime, timezone

        from app.core.utilities import DateTimeUtils

        dt = datetime(2024, 1, 15, 10, 30, 0, tzinfo=timezone.utc)
        iso_str = DateTimeUtils.to_iso(dt)

        assert "2024-01-15" in iso_str
        assert "10:30:00" in iso_str

    def test_human_readable_duration(self):
        """Test human readable duration formatting."""
        from app.core.utilities import DateTimeUtils

        assert DateTimeUtils.human_readable_duration(0.5) == "500ms"
        assert DateTimeUtils.human_readable_duration(30) == "30.0s"
        assert DateTimeUtils.human_readable_duration(90) == "1.5m"
        assert DateTimeUtils.human_readable_duration(3700) == "1.0h"


class TestCacheManager:
    """Tests for CacheManager."""

    def test_cache_manager_singleton(self):
        """Test CacheManager is a singleton."""
        from app.core.utilities import CacheManager

        manager1 = CacheManager()
        manager2 = CacheManager()

        assert manager1 is manager2

    def test_cache_manager_backend(self):
        """Test CacheManager backend selection."""
        from app.core.utilities import CacheBackend, get_cache_manager

        manager = get_cache_manager()
        # In test environment, should use memory backend
        assert manager.backend in [CacheBackend.MEMORY, CacheBackend.REDIS]

    def test_cache_manager_stats(self):
        """Test CacheManager stats."""
        from app.core.utilities import get_cache_manager

        manager = get_cache_manager()
        stats = manager.get_stats()

        assert "backend" in stats
        assert "size" in stats or "connected" in stats
