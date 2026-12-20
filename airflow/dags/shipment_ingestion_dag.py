
from datetime import datetime, timedelta

import os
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


# Function to fetch shipment data from FastAPI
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


# Define the Airflow DAG
with DAG(
    dag_id="pharmaceutical_shipment_ingestion",
    default_args=default_args,
    description="Fetch pharmaceutical shipment data from FastAPI",
    start_date=datetime(2026, 12, 20),
    schedule="*/5 * * * *",
    catchup=False,
    tags=["life-sciences", "ingestion"],
) as dag:

        fetch_shipment_task = PythonOperator(
        task_id="fetch_shipments",
        python_callable=fetch_shipments,
    )
