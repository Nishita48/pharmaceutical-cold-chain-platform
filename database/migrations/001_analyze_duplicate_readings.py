
import sys
from pathlib import Path

# Add project root to Python import path.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from database.connection import get_connection


def analyze_duplicates():
    """Analyze duplicate readings without modifying database records."""

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            # 1. Duplicate summary
            cursor.execute("""
                SELECT
                    COUNT(*) AS duplicate_groups,
                    SUM(reading_count - 1) AS extra_raw_rows,
                    SUM(cleaned_count - 1) AS extra_cleaned_rows
                FROM (
                    SELECT
                        r.shipment_id,
                        r.recorded_at,
                        COUNT(*) AS reading_count,
                        COUNT(cr.reading_id) AS cleaned_count
                    FROM sensor_readings_raw r
                    LEFT JOIN sensor_readings_cleaned cr
                        ON cr.raw_reading_id = r.raw_reading_id
                    GROUP BY r.shipment_id, r.recorded_at
                    HAVING COUNT(*) > 1
                ) duplicates;
            """)

            summary = cursor.fetchone()

            print("\nDUPLICATE ANALYSIS SUMMARY")
            print("--------------------------")
            print("Duplicate groups:", summary[0])
            print("Extra raw rows:", summary[1])
            print("Extra cleaned rows:", summary[2])

            # 2. Display sample duplicate groups
            cursor.execute("""
                SELECT
                    r.shipment_id,
                    r.recorded_at,
                    COUNT(*) AS raw_count,
                    COUNT(cr.reading_id) AS cleaned_count,
                    ARRAY_AGG(
                        r.raw_reading_id
                        ORDER BY r.raw_reading_id
                    ) AS raw_ids,
                    ARRAY_AGG(
                        cr.reading_id
                        ORDER BY r.raw_reading_id
                    ) FILTER (
                        WHERE cr.reading_id IS NOT NULL
                    ) AS cleaned_ids
                FROM sensor_readings_raw r
                LEFT JOIN sensor_readings_cleaned cr
                    ON cr.raw_reading_id = r.raw_reading_id
                GROUP BY r.shipment_id, r.recorded_at
                HAVING COUNT(*) > 1
                ORDER BY r.shipment_id, r.recorded_at
                LIMIT 10;
            """)

            print("\nSAMPLE DUPLICATE GROUPS")
            print("-----------------------")

            for row in cursor.fetchall():
                print(row)

    finally:
        connection.close()


def validate_raw_cleaned_consistency():
    """Verify that raw and cleaned records match."""

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT
                    COUNT(*) FILTER (
                        WHERE cr.reading_id IS NULL
                    ) AS missing_cleaned,

                    COUNT(*) FILTER (
                        WHERE cr.shipment_id
                                IS DISTINCT FROM r.shipment_id
                           OR cr.recorded_at
                                IS DISTINCT FROM r.recorded_at
                           OR cr.temperature_c
                                IS DISTINCT FROM r.temperature_c
                           OR cr.humidity_percent
                                IS DISTINCT FROM r.humidity_percent
                           OR cr.latitude
                                IS DISTINCT FROM r.latitude
                           OR cr.longitude
                                IS DISTINCT FROM r.longitude
                    ) AS mismatched_records

                FROM sensor_readings_raw r
                LEFT JOIN sensor_readings_cleaned cr
                    ON cr.raw_reading_id = r.raw_reading_id;
            """)

            missing, mismatched = cursor.fetchone()

            print("\nRAW-CLEANED CONSISTENCY CHECK")
            print("-----------------------------")
            print(
                "Raw records without cleaned records:",
                missing
            )
            print(
                "Records with mismatched values:",
                mismatched
            )

            if missing == 0 and mismatched == 0:
                print("\nAll raw and cleaned records are consistent.")
            else:
                print("\nWARNING: Data inconsistencies detected.")

    finally:
        connection.close()


if __name__ == "__main__":
    analyze_duplicates()
    validate_raw_cleaned_consistency()
