from datetime import datetime, timedelta

import os
import requests

from airflow import DAG
from airflow.providers.standard.operators.python import PythonOperator

API_URL = os.getenv(
    "API_URL",
    "http://host.docker.internal:8000"
)