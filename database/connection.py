
import os

import psycopg
from dotenv import load_dotenv

# Load environment variables from the project root
load_dotenv()


def get_connection():
    """Create and return a PostgreSQL database connection."""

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
        raise ValueError(
            f"Missing database configuration: {missing_variables}"
        )

    connection = psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )

    return connection


def test_connection():
    """Test the PostgreSQL connection."""

    connection = None

    try:
        connection = get_connection()

        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT current_database(), current_user;"
            )

            result = cursor.fetchone()

        print("PostgreSQL connection successful!")
        print(f"Database: {result[0]}")
        print(f"User: {result[1]}")

    except (psycopg.Error, ValueError) as error:
        print(f"Database connection failed: {error}")

    finally:
        if connection is not None:
            connection.close()
            print("Database connection closed.")


if __name__ == "__main__":
    test_connection()
