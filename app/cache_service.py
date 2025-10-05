import json

from app.bootstrap_constants import (
    AVAILABILITY,
    DESCRIPTION,
    IS_MULTIUNIT,
    LOCATION,
    PAYMENT_RULES,
    PHOTOS,
    PRE_PAYMENT_RULE,
    PRICING,
    PRODUCT_IMAGE_TYPES,
    PROPERTY_RULES_DEFAULT,
    ROOM_IMAGE_TYPES,
    SLEEPING,
    UNIT_TYPES,
)
from app.constants import Limits
from app.core.utilities import get_from_cache, get_logger, invalidate_cache, set_to_cache
from app.db import sql_scripts
from app.db.db_manager import Database

logger = get_logger(__name__)

# Cache key for bootstrap data
BOOTSTRAP_CACHE_KEY = "bootstrap:data:v1"


class CacheService:
    @staticmethod
    def setup_cache():
        # Step 1: Create table and seed data
        connection = Database.get_connection()
        try:
            Database.execute_sql(connection, sql_scripts.CREATE_BOOTSTRAP_CACHE_TABLE)
            Database.execute_sql(connection, sql_scripts.SEED_BOOTSTRAP_CACHE)
        finally:
            Database.close_connection(connection)

        # Step 2: Create stored procedure
        connection = Database.get_connection()
        try:
            Database.execute_sql(connection, sql_scripts.REFRESH_CACHE_PROCEDURE)
        finally:
            Database.close_connection(connection)

        # Step 3: Try to run the stored procedure (may fail due to missing tables)
        connection = Database.get_connection()
        try:
            Database.execute_procedure(connection, "sp_refresh_bootstrap_cache")
            # Invalidate in-memory/Redis cache after setup
            invalidate_cache(BOOTSTRAP_CACHE_KEY)
            return {
                "success": True,
                "message": "Cache setup complete with stored procedure and seeded row",
            }
        except (RuntimeError, OSError, ValueError) as e:
            return {
                "success": True,
                "message": f"Cache setup complete but stored procedure failed (this is expected for local DB): {str(e)}",
            }
        finally:
            Database.close_connection(connection)

    @staticmethod
    def get_cache_data():
        """Get bootstrap/cache data with in-memory/Redis caching.

        Caching Flow:
        1. Check in-memory/Redis cache first (fast)
        2. If cache miss, fetch from MySQL database
        3. Store result in cache for future requests (TTL: 1 hour)

        This significantly reduces database load for frequently accessed bootstrap data.
        """
        # Step 1: Try to get from cache first
        cached_data = get_from_cache(BOOTSTRAP_CACHE_KEY)
        if cached_data is not None:
            logger.debug("Bootstrap data served from cache")
            return cached_data

        logger.debug("Bootstrap data cache miss, fetching from database")

        # Step 2: Fetch from database
        connection = Database.get_connection()
        try:
            cache_data = Database.fetch_cache_data(connection)

            if not cache_data:
                return {"statusCode": 404, "error": "Cache not found"}

            property_types = {
                "types": json.loads(cache_data["property_types"]),
            }
            property_rules = {
                **PROPERTY_RULES_DEFAULT,
                "house_rules": json.loads(cache_data["house_rules"]),
            }

            result = {
                "statusCode": 200,
                "message": "Bootstrap data.",
                "version": cache_data["version"],
                "refreshed_at": (
                    cache_data["refreshed_at"].isoformat()
                    if cache_data["refreshed_at"]
                    else None
                ),
                "data": {
                    "currencies": json.loads(cache_data["currencies"]),
                    "unit_types": UNIT_TYPES,
                    "fee_types": json.loads(cache_data["fee_types"]),
                    "product_currencies": json.loads(cache_data["product_currencies"]),
                    "property_types": property_types,
                    "bed_types": json.loads(cache_data["bed_types"]),
                    "facilities": json.loads(cache_data["facilities"]),
                    "property_rules": property_rules,
                    "amenities": json.loads(cache_data["amenities"]),
                    "languages": json.loads(cache_data["languages"]),
                    "countries": json.loads(cache_data["countries"]),
                    "pre_payment_rule": PRE_PAYMENT_RULE,
                    "payment_rules": PAYMENT_RULES,
                    "sleeping": SLEEPING,
                    "location": LOCATION,
                    "photos": PHOTOS,
                    "product_image_types": PRODUCT_IMAGE_TYPES,
                    "room_image_types": ROOM_IMAGE_TYPES,
                    "description": DESCRIPTION,
                    "pricing": PRICING,
                    "availability": AVAILABILITY,
                    "is_multiunit": IS_MULTIUNIT,
                },
            }

            # Step 3: Store in cache (TTL: 1 hour from Limits.BOOTSTRAP_CACHE_TTL)
            set_to_cache(BOOTSTRAP_CACHE_KEY, result, ttl=Limits.BOOTSTRAP_CACHE_TTL)
            logger.info("Bootstrap data cached successfully")

            return result
        finally:
            Database.close_connection(connection)

    @staticmethod
    def refresh_cache():
        """Refresh bootstrap cache from database and invalidate in-memory/Redis cache.

        Flow:
            1. Execute stored procedure to refresh MySQL data
            2. Invalidate in-memory/Redis cache so next request fetches fresh data

        Returns:
            dict: A dictionary containing success status, message, and result.
        """
        connection = Database.get_connection()
        try:
            result = Database.execute_procedure(
                connection, "sp_refresh_bootstrap_cache"
            )
            invalidate_cache(BOOTSTRAP_CACHE_KEY)
            logger.info("Bootstrap cache refreshed and in-memory cache invalidated")
            return {"success": True, "message": "Cache refreshed", "result": result}
        finally:
            Database.close_connection(connection)
