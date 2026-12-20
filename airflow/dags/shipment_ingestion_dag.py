
from datetime import datetime, timedelta
import os
import sys
import requests

from airflow import DAG
from airflow.providers.standard.operators.python import PythonOperator


# FastAPI configuration
API_URL = os.getenv(
    "API_URL",
    "http://host.docker.internal:8000"
)


# Default settings for Airflow tasks
default_args = {
    "owner": "life-sciences",
    "retries": 2,
    "retry_delay": timedelta(minutes=1),
}


# Task 1: Fetch shipment data from FastAPI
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


# Task 2: Insert shipment data into PostgreSQL
def insert_into_database(shipments):

    print("Starting PostgreSQL data insertion...")

    # Add the project root to Python's import path
    sys.path.insert(0, "/opt/life-sciences")

    # Import existing database functions
    from database.insert_data import (
        insert_shipments,
        insert_raw_readings
    )

    # Insert shipment records
    shipment_ids = insert_shipments(shipments)

    print(f"Shipment records processed: {len(shipment_ids)}")

    # Insert raw sensor readings
    insert_raw_readings(shipments)

    print("PostgreSQL data insertion completed successfully!")


# Define the DAG
with DAG(
    dag_id="pharmaceutical_shipment_ingestion",
    default_args=default_args,
    description="Fetch pharmaceutical shipment data and store it in PostgreSQL",
    start_date=datetime(2026, 12, 20),
    schedule="*/5 * * * *",
    catchup=False,
    tags=["life-sciences", "ingestion"],
) as dag:

    # Fetch data from FastAPI
    fetch_shipment_task = PythonOperator(
        task_id="fetch_shipments",
        python_callable=fetch_shipments,
    )

    # Insert fetched data into PostgreSQL
    database_insertion_task = PythonOperator(
        task_id="insert_into_database",
        python_callable=insert_into_database,
        op_args=[fetch_shipment_task.output],
    )

    # Define task execution order
    fetch_shipment_task >> database_insertion_task
