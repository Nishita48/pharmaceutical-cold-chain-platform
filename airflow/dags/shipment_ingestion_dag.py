
from datetime import datetime, timedelta
import os
import sys
import requests
import pendulum

from airflow import DAG
from airflow.providers.standard.operators.python import PythonOperator


API_URL = os.getenv("API_URL", "http://host.docker.internal:8000")


default_args = {
    "owner": "life-sciences",
    "retries": 2,
    "retry_delay": timedelta(minutes=1),
}


def fetch_shipments():
    print("Starting shipment ingestion...")

    response = requests.get(
        f"{API_URL}/shipments",
        timeout=30
    )
    response.raise_for_status()

    data = response.json()
    shipments = data.get("shipments", [])

    if not shipments:
        raise ValueError("No shipment data received from API")

    print(f"Total shipments fetched: {len(shipments)}")

    return shipments


def insert_shipments_task(shipments):
    print("Inserting shipment records...")

    sys.path.insert(0, "/opt/life-sciences")

    from database.insert_data import insert_shipments

    shipment_ids = insert_shipments(shipments)

    print(f"Shipment records processed: {len(shipment_ids)}")


def insert_raw_readings_task(shipments):
    print("Inserting raw sensor readings...")

    sys.path.insert(0, "/opt/life-sciences")

    from database.insert_data import insert_raw_readings

    insert_raw_readings(shipments)

    print("Raw sensor reading insertion completed.")


def clean_and_insert_readings_task():
    print("Cleaning raw sensor readings...")

    sys.path.insert(0, "/opt/life-sciences")

    from database.insert_data import insert_cleaned_readings

    inserted_count, rejected_readings = insert_cleaned_readings()

    print(f"Cleaned readings inserted: {inserted_count}")
    print(f"Rejected readings: {len(rejected_readings)}")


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
    )

    insert_shipments = PythonOperator(
        task_id="insert_shipments",
        python_callable=insert_shipments_task,
        op_args=[fetch_shipment_task.output],
    )

    insert_raw_readings = PythonOperator(
        task_id="insert_raw_readings",
        python_callable=insert_raw_readings_task,
        op_args=[fetch_shipment_task.output],
    )

    clean_readings = PythonOperator(
        task_id="clean_and_insert_readings",
        python_callable=clean_and_insert_readings_task,
    )
fetch_shipment_task >> insert_shipments >> insert_raw_readings >> clean_readings
