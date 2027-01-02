
import logging

from database.connection import get_connection


logger = logging.getLogger(__name__)


def fetch_recent_shipment_readings(shipment_id, limit=12):
    """
    Fetch recent cleaned sensor readings for one shipment.

    Returns readings in chronological order.
    """

    if not isinstance(shipment_id, int) or shipment_id <= 0:
        raise ValueError("Invalid shipment_id.")

    if not isinstance(limit, int) or limit < 12:
        raise ValueError("At least 12 readings must be requested.")

    query = """
        SELECT
            cr.reading_id,
            cr.shipment_id,
            cr.temperature_c,
            cr.humidity_percent,
            cr.latitude,
            cr.longitude,
            cr.recorded_at,
            m.min_temperature_c,
            m.max_temperature_c

        FROM sensor_readings_cleaned cr

        JOIN shipments s
            ON cr.shipment_id = s.shipment_id

        JOIN medicines m
            ON s.medicine_id = m.medicine_id

        WHERE cr.shipment_id = %s

        ORDER BY cr.recorded_at DESC

        LIMIT %s;
    """

    connection = None

    try:
        connection = get_connection()

        with connection.cursor() as cursor:
            cursor.execute(
                query,
                (shipment_id, limit)
            )

            rows = cursor.fetchall()

        readings = []

        for row in rows:
            readings.append({
                "reading_id": row[0],
                "shipment_id": row[1],
                "temperature_c": float(row[2]),
                "humidity_percent": float(row[3]),
                "latitude": float(row[4]),
                "longitude": float(row[5]),
                "recorded_at": row[6],
                "min_temperature_c": float(row[7]),
                "max_temperature_c": float(row[8]),
            })

        # SQL retrieves newest first.
        # Feature engineering requires oldest first.
        readings.reverse()

        logger.info(
            "Retrieved %d recent readings for shipment %s",
            len(readings),
            shipment_id
        )

        return readings

    except Exception:
        logger.exception(
            "Failed to retrieve recent readings for shipment %s",
            shipment_id
        )
        raise

    finally:
        if connection is not None:
            connection.close()
