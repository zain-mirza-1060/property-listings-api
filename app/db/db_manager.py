from typing import Any, Dict

import mysql.connector

from app.config import settings
from app.core.utilities import get_logger, retry_database

from .sql_scripts import CREATE_BOOTSTRAP_CACHE_TABLE, SEED_BOOTSTRAP_CACHE

logger = get_logger(__name__)


class Database:
    @staticmethod
    @retry_database(max_attempts=3, initial_delay=0.5)
    def get_connection():
        """Get database connection with automatic retry on connection failures.

        Retry Logic:
        - Max 3 attempts
        - Exponential backoff (0.5s, 1s, 2s)
        - Retries on: ConnectionError, TimeoutError, mysql.connector.Error
        """
        # Use settings configuration (which loads from environment-specific config)
        host = settings.MYSQL_DB_HOST
        port = settings.MYSQL_DB_PORT
        user = settings.MYSQL_DB_USERNAME
        password = settings.MYSQL_DB_PASSWORD
        db = settings.MYSQL_DB_NAME

        logger.debug(f"Connecting to MySQL: {host}:{port}/{db}")

        connection = mysql.connector.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=db,
            charset="utf8mb4",
            autocommit=True,
        )
        return connection

    @staticmethod
    def close_connection(connection):
        if connection:
            connection.close()

    @staticmethod
    def execute_sql(connection, sql: str) -> None:
        cursor = connection.cursor()
        try:
            cursor.execute(sql)
            # Consume any results to avoid "Unread result found" error
            if cursor.description:  # If there are results
                cursor.fetchall()
        finally:
            cursor.close()

    @staticmethod
    def execute_procedure(connection, procedure_name: str) -> Dict[str, Any]:
        cursor = connection.cursor()
        try:
            cursor.callproc(procedure_name)
            return {"success": True}
        finally:
            cursor.close()

    @staticmethod
    def fetch_cache_data(connection) -> Dict[str, Any]:
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM lnp_bootstrap_cache WHERE id = 1")
            result = cursor.fetchone()
            return result
        finally:
            cursor.close()

    @staticmethod
    def setup_cache_table(connection):
        Database.execute_sql(connection, CREATE_BOOTSTRAP_CACHE_TABLE)
        Database.execute_sql(connection, SEED_BOOTSTRAP_CACHE)
        return {"success": True, "message": "Cache table created and seeded"}
