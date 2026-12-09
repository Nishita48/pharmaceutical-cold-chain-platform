
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException


# Initialize FastAPI application
app = FastAPI(
    title="Pharmaceutical Cold Chain API",
    description="Mock API for pharmaceutical shipment and sensor data",
    version="1.0.0"
)


# Locate the generated shipment JSON file
DATA_FILE = (
    Path(__file__).resolve().parent.parent
    / "data-generator"
    / "generated_shipments.json"
)


def load_shipments():
    """Read shipment data from the generated JSON file."""

    if not DATA_FILE.exists():
        raise HTTPException(
            status_code=500,
            detail="Shipment data file not found. Run the data generator first."
        )

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            return json.load(file)

    except json.JSONDecodeError:
        raise HTTPException(
            status_code=500,
            detail="Shipment data file contains invalid JSON."
        )


# Root endpoint
@app.get("/")
def home():
    return {
        "message": "Pharmaceutical Cold Chain API is running"
    }


# Get all shipments
@app.get("/shipments")
def get_all_shipments():

    shipments = load_shipments()

    return {
        "total_shipments": len(shipments),
        "shipments": shipments
    }


# Get a particular shipment using its shipment code
@app.get("/shipments/{shipment_code}")
def get_shipment(shipment_code: str):

    shipments = load_shipments()

    for shipment in shipments:
        if shipment["shipment_code"] == shipment_code:
            return shipment

    raise HTTPException(
        status_code=404,
        detail=f"Shipment {shipment_code} not found"
    )
