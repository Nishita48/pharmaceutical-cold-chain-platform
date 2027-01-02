
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from database.connection import get_connection


def get_duplicate_summary(cursor):
    """Return the number of canonical and duplicate readings."""

    cursor.execute("""
        WITH ranked AS (
            SELECT
                raw_reading_id,
                ROW_NUMBER() OVER (
                    PARTITION BY shipment_id, recorded_at
                    ORDER BY raw_reading_id
                ) AS rn
            FROM sensor_readings_raw
        )
        SELECT
            COUNT(*) FILTER (WHERE rn = 1),
            COUNT(*) FILTER (WHERE rn > 1)
        FROM ranked;
    """)

    return cursor.fetchone()


def analyze_cleanup():
    """Perform a read-only duplicate analysis."""

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            keep_count, remove_count = get_duplicate_summary(cursor)

            cursor.execute("""
                WITH ranked AS (
                    SELECT
                        raw_reading_id,
                        ROW_NUMBER() OVER (
                            PARTITION BY shipment_id, recorded_at
                            ORDER BY raw_reading_id
                        ) AS rn
                    FROM sensor_readings_raw
                )
                SELECT COUNT(*)
                FROM ranked r
                JOIN sensor_readings_cleaned cr
                    ON cr.raw_reading_id = r.raw_reading_id
                WHERE r.rn > 1;
            """)

            cleaned_remove_count = cursor.fetchone()[0]

            cursor.execute("""
                WITH ranked AS (
                    SELECT
                        raw_reading_id,
                        ROW_NUMBER() OVER (
                            PARTITION BY shipment_id, recorded_at
                            ORDER BY raw_reading_id
                        ) AS rn
                    FROM sensor_readings_raw
                )
                SELECT COUNT(*)
                FROM ranked r
                JOIN sensor_readings_cleaned cr
                    ON cr.raw_reading_id = r.raw_reading_id
                JOIN alerts a
                    ON a.reading_id = cr.reading_id
                WHERE r.rn > 1;
            """)

            alert_references = cursor.fetchone()[0]

            print("\nHISTORICAL DEDUPLICATION DRY RUN")
            print("--------------------------------")
            print("Canonical raw records:", keep_count)
            print("Duplicate raw records:", remove_count)
            print("Duplicate cleaned records:", cleaned_remove_count)
            print("Duplicate readings referenced by alerts:", alert_references)
            print("\nNo database records were modified.")

    finally:
        connection.close()


def apply_cleanup():
    """Remove duplicate readings safely inside one transaction."""

    connection = get_connection()

    try:
        with connection.transaction():
            with connection.cursor() as cursor:

                # Prevent concurrent changes during cleanup.
                cursor.execute("""
                    LOCK TABLE sensor_readings_raw
                    IN ACCESS EXCLUSIVE MODE;
                """)

                cursor.execute("""
                    LOCK TABLE sensor_readings_cleaned
                    IN ACCESS EXCLUSIVE MODE;
                """)

                cursor.execute("""
                    LOCK TABLE alerts
                    IN SHARE MODE;
                """)

                # Recalculate duplicate IDs after acquiring locks.
                cursor.execute("""
                    CREATE TEMP TABLE duplicate_raw_ids
                    ON COMMIT DROP AS
                    SELECT raw_reading_id
                    FROM (
                        SELECT
                            raw_reading_id,
                            ROW_NUMBER() OVER (
                                PARTITION BY shipment_id, recorded_at
                                ORDER BY raw_reading_id
                            ) AS rn
                        FROM sensor_readings_raw
                    ) ranked
                    WHERE rn > 1;
                """)

                cursor.execute("""
                    SELECT COUNT(*) FROM duplicate_raw_ids;
                """)

                duplicate_count = cursor.fetchone()[0]

                # Ensure every duplicate has a cleaned counterpart.
                cursor.execute("""
                    SELECT COUNT(*)
                    FROM duplicate_raw_ids d
                    LEFT JOIN sensor_readings_cleaned cr
                        ON cr.raw_reading_id = d.raw_reading_id
                    WHERE cr.reading_id IS NULL;
                """)

                missing_cleaned = cursor.fetchone()[0]

                if missing_cleaned > 0:
                    raise RuntimeError(
                        f"{missing_cleaned} duplicate raw records "
                        "have no cleaned counterpart."
                    )

                # Ensure no duplicate cleaned record is referenced by an alert.
                cursor.execute("""
                    SELECT COUNT(*)
                    FROM duplicate_raw_ids d
                    JOIN sensor_readings_cleaned cr
                        ON cr.raw_reading_id = d.raw_reading_id
                    JOIN alerts a
                        ON a.reading_id = cr.reading_id;
                """)

                alert_references = cursor.fetchone()[0]

                if alert_references > 0:
                    raise RuntimeError(
                        f"{alert_references} duplicate readings are "
                        "referenced by alerts. Cleanup cancelled."
                    )

                # Delete cleaned duplicates first to satisfy foreign keys.
                cursor.execute("""
                    DELETE FROM sensor_readings_cleaned cr
                    USING duplicate_raw_ids d
                    WHERE cr.raw_reading_id = d.raw_reading_id;
                """)

                cleaned_deleted = cursor.rowcount

                # Delete corresponding raw duplicates.
                cursor.execute("""
                    DELETE FROM sensor_readings_raw r
                    USING duplicate_raw_ids d
                    WHERE r.raw_reading_id = d.raw_reading_id;
                """)

                raw_deleted = cursor.rowcount

                if raw_deleted != duplicate_count:
                    raise RuntimeError(
                        "Unexpected raw deletion count."
                    )

                if cleaned_deleted != duplicate_count:
                    raise RuntimeError(
                        "Unexpected cleaned deletion count."
                    )

                # Add database-level duplicate protection.
                cursor.execute("""
                    ALTER TABLE sensor_readings_raw
                    ADD CONSTRAINT uq_raw_shipment_recorded_at
                    UNIQUE (shipment_id, recorded_at);
                """)

                # Verify final table counts.
                cursor.execute("""
                    SELECT COUNT(*) FROM sensor_readings_raw;
                """)

                final_raw_count = cursor.fetchone()[0]

                cursor.execute("""
                    SELECT COUNT(*) FROM sensor_readings_cleaned;
                """)

                final_cleaned_count = cursor.fetchone()[0]

                if final_raw_count != final_cleaned_count:
                    raise RuntimeError(
                        "Raw and cleaned record counts do not match."
                    )

                print("\nCLEANUP COMPLETED")
                print("-----------------")
                print("Raw duplicate records deleted:", raw_deleted)
                print("Cleaned duplicate records deleted:", cleaned_deleted)
                print("Final raw records:", final_raw_count)
                print("Final cleaned records:", final_cleaned_count)
                print("Unique constraint created successfully.")

    finally:
        connection.close()


if __name__ == "__main__":

    if "--apply" in sys.argv:
        print("WARNING: Applying historical database cleanup.")
        print("The operation will modify PostgreSQL.")

        confirmation = input(
            "\nType APPLY to continue: "
        )

        if confirmation == "APPLY":
            apply_cleanup()
        else:
            print("Cleanup cancelled.")

    else:
        analyze_cleanup()
