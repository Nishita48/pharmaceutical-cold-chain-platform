
from datetime import datetime, timedelta

import os
import requests

from airflow import DAG
from airflow.providers.standard.operators.python import PythonOperator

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
