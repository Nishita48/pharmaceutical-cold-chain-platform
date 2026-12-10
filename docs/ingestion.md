# Python API Ingestion Module

## 1. Overview

The Python API Ingestion module retrieves pharmaceutical shipment and sensor data from the FastAPI mock endpoint.

It acts as the data extraction layer between the mock API and the subsequent data validation and cleaning process.

The module retrieves shipment information, extracts individual sensor readings, and organizes them into a structured format for further processing.

## 2. Objectives

- Connect to the FastAPI mock endpoint.
- Retrieve generated shipment information.
- Extract individual sensor readings from each shipment.
- Organize extracted readings into a structured format.
- Handle API connection failures, request timeouts, and HTTP errors.

## 3. Module Location

```text
ingestion/
├── fetch_shipments.py
└── validate_data.py
```

The main implementation is available in `fetch_shipments.py`.

## 4. Data Flow

1. The data generator produces synthetic shipment and sensor data.
2. The FastAPI mock endpoint exposes the generated shipment data.
3. The Python ingestion module sends an HTTP GET request to the API.
4. The API returns shipment information in JSON format.
5. The ingestion module extracts individual sensor readings from each shipment.
6. The extracted readings are organized into a structured list.
7. The readings are passed to the next stage: data validation and cleaning.

## 5. API Endpoint Used

**Base URL:**

```text
http://127.0.0.1:8000
```

**Endpoint:**

```http
GET /shipments
```

This endpoint retrieves all available shipment records from the FastAPI mock API.

## 6. Extracted Data Fields

Each extracted sensor reading contains the following fields:

| Field | Description |
|---|---|
| shipment_code | Unique shipment identifier |
| medicine_code | Medicine identifier |
| vehicle_code | Transport vehicle identifier |
| temperature_c | Recorded temperature in Celsius |
| humidity_percent | Recorded humidity percentage |
| latitude | GPS latitude |
| longitude | GPS longitude |
| recorded_at | Sensor reading timestamp |

## 7. Implementation Details

The ingestion module contains three main functions.

### fetch_all_shipments()

- Sends a GET request to the `/shipments` endpoint.
- Retrieves shipment data from the FastAPI server.
- Handles connection errors, timeouts, HTTP errors, and other request exceptions.
- Returns the retrieved shipment records.

### extract_sensor_readings(shipments)

- Iterates through the retrieved shipment records.
- Extracts individual sensor readings.
- Associates each reading with its shipment, medicine, and vehicle identifiers.
- Returns a structured list of sensor readings.

### main()

- Starts the ingestion process.
- Fetches shipment data.
- Extracts sensor readings.
- Displays the total number of shipments and extracted readings.
- Prints a sample sensor record.

## 8. Execution Instructions

### Prerequisites

- Python installed.
- Required Python package installed.
- Synthetic shipment data generated.

Install the required dependency:

```powershell
python -m pip install requests
```

### Start the FastAPI server

From the project root, execute:

```powershell
python -m uvicorn api.main:app --reload
```

### Run the ingestion module

Open another terminal at the project root and execute:

```powershell
python ingestion/fetch_shipments.py
```

## 9. Testing Results

The ingestion module was successfully tested using the generated shipment dataset.

Sample execution results:

| Metric | Result |
|---|---:|
| Shipments retrieved | 5 |
| Sensor readings extracted | 50 |
| Execution status | Successful |

A sample extracted sensor reading was also verified during execution.

The generated dataset may produce different results when the data generator is executed again.

## 10. Error Handling

The module handles the following situations:

- **Connection Error:** Occurs when the FastAPI server is unavailable.
- **Timeout Error:** Occurs when the API request takes too long.
- **HTTP Error:** Handles unsuccessful HTTP responses.
- **Request Exception:** Handles other request-related failures.

## 11. Integration with Data Validation

The extracted sensor readings are passed to the data validation module.

The validation module checks:

- Missing or incomplete fields.
- Invalid temperature and humidity values.
- Invalid GPS coordinates.
- Incorrect timestamp formats.
- Unknown medicine codes.
- Temperature threshold breaches.

This ensures that sensor readings are checked before further database processing.

## 12. Next Development Stage

The next stage is **PostgreSQL Database Integration**.

The validated sensor readings will be prepared for storage in PostgreSQL, allowing shipment information and sensor observations to be maintained for monitoring and further analysis.

---

**Module Status:** Implemented and tested.

**Implementation File:** `ingestion/fetch_shipments.py`

**Related Documentation:** `docs/validation.md`

**GitHub Commit:** `291ee3e feat(ingestion): fetch shipment data from FastAPI`
