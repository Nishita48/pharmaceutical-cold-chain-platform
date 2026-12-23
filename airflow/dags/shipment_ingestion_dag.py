
from datetime import timedelta
import os
import sys
import logging
import requests
import pendulum

from airflow import DAG
from airflow.providers.standard.operators.python import PythonOperator


logger = logging.getLogger(__name__)

API_URL = os.getenv("API_URL", "http://host.docker.internal:8000")


default_args = {
    "owner": "life-sciences",
    "retries": 2,
    "retry_delay": timedelta(minutes=1),
}


# -----------------------------------------
# Airflow Task Monitoring Callbacks
# -----------------------------------------

def task_success_callback(context):
    """Log successful Airflow task execution."""

    task_instance = context["task_instance"]



    logger.info(
        "TASK SUCCESS | DAG: %s | Task: %s | Execution Date: %s",
        task_instance.dag_id,
        task_instance.task_id,
        context.get("logical_date")
    )


def task_failure_callback(context):
    """Log failed Airflow task execution."""

    task_instance = context["task_instance"]
    exception = context.get("exception")

    logger.error(
        "TASK FAILURE | DAG: %s | Task: %s | Execution Date: %s | Error: %s",
        task_instance.dag_id,
        task_instance.task_id,
        context.get("logical_date"),
        exception
    )


def task_retry_callback(context):
    """Log Airflow task retry attempts."""

    task_instance = context["task_instance"]

    logger.warning(
        "TASK RETRY | DAG: %s | Task: %s | Attempt: %s",
        task_instance.dag_id,
        task_instance.task_id,
        task_instance.try_number
    )


# -----------------------------------------
# Shipment Ingestion Functions
# -----------------------------------------

def fetch_shipments():
    logger.info("Starting shipment ingestion")

    response = requests.get(
        f"{API_URL}/shipments",
        timeout=30
    )
    response.raise_for_status()

    data = response.json()
    shipments = data.get("shipments", [])

    if not shipments:
        raise ValueError("No shipment data received from API")

    logger.info("Total shipments fetched: %d", len(shipments))

    return shipments


def insert_shipments_task(shipments):
    logger.info("Inserting shipment records")

    sys.path.insert(0, "/opt/life-sciences")

    from database.insert_data import insert_shipments

    shipment_ids = insert_shipments(shipments)

    logger.info(
        "Shipment records processed: %d",
        len(shipment_ids)
    )


def insert_raw_readings_task(shipments):
    logger.info("Inserting raw sensor readings")

    sys.path.insert(0, "/opt/life-sciences")

    from database.insert_data import insert_raw_readings

    insert_raw_readings(shipments)

    logger.info("Raw sensor reading insertion completed")


def clean_and_insert_readings_task():
    logger.info("Cleaning raw sensor readings")

    sys.path.insert(0, "/opt/life-sciences")

    from database.insert_data import insert_cleaned_readings

    inserted_count, rejected_readings = insert_cleaned_readings()

    logger.info("Cleaned readings inserted: %d", inserted_count)
    logger.info("Rejected readings: %d", len(rejected_readings))


# -----------------------------------------
# Airflow DAG Definition
# -----------------------------------------

with DAG(
    dag_id="pharmaceutical_shipment_ingestion",
    default_args=default_args,
    description="Fetch, store, and clean pharmaceutical shipment data",
    start_date=pendulum.datetime(2026, 12, 20, tz="Asia/Kolkata"),
    schedule="*/5 * * * *",
    catchup=False,
    tags=["life-sciences", "ingestion"],
) as dag:

    fetch_shipment_task = PythonOperator(
        task_id="fetch_shipments",
        python_callable=fetch_shipments,
        on_success_callback=task_success_callback,
        on_failure_callback=task_failure_callback,
        on_retry_callback=task_retry_callback,
    )

    insert_shipments = PythonOperator(
        task_id="insert_shipments",
        python_callable=insert_shipments_task,
        op_args=[fetch_shipment_task.output],
        on_success_callback=task_success_callback,
        on_failure_callback=task_failure_callback,
        on_retry_callback=task_retry_callback,
    )

    insert_raw_readings = PythonOperator(
        task_id="insert_raw_readings",
        python_callable=insert_raw_readings_task,
        op_args=[fetch_shipment_task.output],
        on_success_callback=task_success_callback,
        on_failure_callback=task_failure_callback,
        on_retry_callback=task_retry_callback,
    )

    clean_readings = PythonOperator(
        task_id="clean_and_insert_readings",
        python_callable=clean_and_insert_readings_task,
        on_success_callback=task_success_callback,
        on_failure_callback=task_failure_callback,
        on_retry_callback=task_retry_callback,
    )


# -----------------------------------------
# Task Dependencies
# -----------------------------------------

fetch_shipment_task >> insert_shipments >> insert_raw_readings >> clean_readings
