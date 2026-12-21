from utils.logging_config import configure_logging
import os
import logging

import psycopg
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# Load environment variables from the project root
load_dotenv()


def get_connection():
    """Create and return a PostgreSQL database connection."""

    logger.info("Attempting to connect to PostgreSQL database")

    required_variables = [
        "DB_HOST",
        "DB_PORT",
        "DB_NAME",
        "DB_USER",
        "DB_PASSWORD"
    ]

    missing_variables = [
        variable
        for variable in required_variables
        if not os.getenv(variable)
    ]

    if missing_variables:
        logger.error(
            "Missing database configuration: %s",
            missing_variables
        )
        raise ValueError(
            f"Missing database configuration: {missing_variables}"
        )

    try:
        connection = psycopg.connect(
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD")
        )

        logger.info("PostgreSQL database connection successful")

        return connection

    except psycopg.Error:
        logger.exception("Failed to connect to PostgreSQL database")
        raise


def test_connection():
    """Test the PostgreSQL connection."""

    connection = None

    try:
        logger.info("Starting PostgreSQL connection test")

        connection = get_connection()

        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT current_database(), current_user;"
            )

            result = cursor.fetchone()

        logger.info("PostgreSQL connection test successful")
        logger.info("Connected database: %s", result[0])
        logger.info("Connected user: %s", result[1])

    except (psycopg.Error, ValueError):
        logger.exception("Database connection test failed")

    finally:
        if connection is not None:
            connection.close()
            logger.info("PostgreSQL database connection closed")


if __name__ == "__main__":
    configure_logging()
    test_connection()