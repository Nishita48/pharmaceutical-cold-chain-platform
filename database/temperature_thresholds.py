
import logging
import math

from database.connection import get_connection

logger = logging.getLogger(__name__)


def validate_thresholds(min_temperature_c, max_temperature_c):
    """Validate minimum and maximum medicine storage temperatures."""

    if isinstance(min_temperature_c, bool) or not isinstance(
        min_temperature_c, (int, float)
    ):
        raise ValueError("Minimum temperature must be numeric.")

    if isinstance(max_temperature_c, bool) or not isinstance(
        max_temperature_c, (int, float)
    ):
        raise ValueError("Maximum temperature must be numeric.")

    if not math.isfinite(min_temperature_c):
        raise ValueError("Minimum temperature must be a finite number.")

    if not math.isfinite(max_temperature_c):
        raise ValueError("Maximum temperature must be a finite number.")

    if min_temperature_c >= max_temperature_c:
        raise ValueError(
            "Minimum temperature must be lower than maximum temperature."
        )

    return True


def get_medicine_thresholds(medicine_code):
    """Retrieve configured temperature thresholds for one medicine."""

    if not medicine_code or not isinstance(medicine_code, str):
        raise ValueError("A valid medicine code must be provided.")

    connection = None

    try:
        connection = get_connection()

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    medicine_code,
                    medicine_name,
                    min_temperature_c,
                    max_temperature_c
                FROM public.medicines
                WHERE medicine_code = %s;
                """,
                (medicine_code,)
            )

            medicine = cursor.fetchone()

        if medicine is None:
            raise ValueError(f"Medicine not found: {medicine_code}")

        min_temperature_c = float(medicine[2])
        max_temperature_c = float(medicine[3])

        validate_thresholds(
            min_temperature_c,
            max_temperature_c
        )

        return {
            "medicine_code": medicine[0],
            "medicine_name": medicine[1],
            "min_temperature_c": min_temperature_c,
            "max_temperature_c": max_temperature_c,
        }

    except Exception:
        logger.exception(
            "Failed to retrieve thresholds for medicine %s",
            medicine_code
        )
        raise

    finally:
        if connection is not None:
            connection.close()


def get_all_medicine_thresholds():
    """Retrieve configured temperature thresholds for all medicines."""

    connection = None

    try:
        connection = get_connection()

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    medicine_code,
                    medicine_name,
                    min_temperature_c,
                    max_temperature_c
                FROM public.medicines
                ORDER BY medicine_id;
                """
            )

            medicines = cursor.fetchall()

        results = []

        for medicine in medicines:
            min_temperature_c = float(medicine[2])
            max_temperature_c = float(medicine[3])

            validate_thresholds(
                min_temperature_c,
                max_temperature_c
            )

            results.append({
                "medicine_code": medicine[0],
                "medicine_name": medicine[1],
                "min_temperature_c": min_temperature_c,
                "max_temperature_c": max_temperature_c,
            })

        return results

    except Exception:
        logger.exception(
            "Failed to retrieve medicine temperature thresholds"
        )
        raise

    finally:
        if connection is not None:
            connection.close()


def update_medicine_thresholds(
    medicine_code,
    min_temperature_c,
    max_temperature_c
):
    """Update the configured temperature thresholds for a medicine."""

    if not medicine_code or not isinstance(medicine_code, str):
        raise ValueError("A valid medicine code must be provided.")

    validate_thresholds(
        min_temperature_c,
        max_temperature_c
    )

    connection = None

    try:
        connection = get_connection()

        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE public.medicines
                SET
                    min_temperature_c = %s,
                    max_temperature_c = %s
                WHERE medicine_code = %s
                RETURNING
                    medicine_code,
                    medicine_name,
                    min_temperature_c,
                    max_temperature_c;
                """,
                (
                    min_temperature_c,
                    max_temperature_c,
                    medicine_code
                )
            )

            medicine = cursor.fetchone()

            if medicine is None:
                raise ValueError(
                    f"Medicine not found: {medicine_code}"
                )

        connection.commit()

        logger.info(
            "Temperature thresholds updated for medicine %s",
            medicine_code
        )

        return {
            "medicine_code": medicine[0],
            "medicine_name": medicine[1],
            "min_temperature_c": float(medicine[2]),
            "max_temperature_c": float(medicine[3]),
        }

    except Exception:
        if connection is not None:
            connection.rollback()

        logger.exception(
            "Failed to update thresholds for medicine %s",
            medicine_code
        )
        raise

    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    print("\nMEDICINE TEMPERATURE THRESHOLDS")
    print("=" * 60)

    for medicine in get_all_medicine_thresholds():
        print(f"\nMedicine: {medicine['medicine_name']}")
        print(f"Code: {medicine['medicine_code']}")
        print(f"Minimum temperature: {medicine['min_temperature_c']} °C")
        print(f"Maximum temperature: {medicine['max_temperature_c']} °C")
